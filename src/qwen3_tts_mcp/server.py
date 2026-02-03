"""
Qwen3 TTS MCP Server
Claude Code에서 음성 합성, Voice Cloning, Voice Design 기능 제공
"""
import os
import sys
import json
import subprocess
import shutil
import time
from datetime import datetime
from pathlib import Path
from typing import Optional

from mcp.server import Server
from mcp.server.stdio import stdio_server
from mcp.types import Tool, TextContent

# Configuration
QWEN3_TTS_PATH = os.environ.get("QWEN3_TTS_PATH", os.path.expanduser("~/Dev/tools/qwen3-tts"))
MODELS_DIR = os.path.join(QWEN3_TTS_PATH, "models")
VOICES_DIR = os.path.join(QWEN3_TTS_PATH, "voices")
OUTPUT_DIR = os.path.join(QWEN3_TTS_PATH, "outputs")
VENV_PYTHON = os.path.join(QWEN3_TTS_PATH, ".venv", "bin", "python")

# Speaker presets
SPEAKERS = {
    "English": ["Ryan", "Aiden", "Ethan", "Chelsie", "Serena", "Vivian"],
    "Chinese": ["Vivian", "Serena", "Uncle_Fu", "Dylan", "Eric"],
    "Japanese": ["Ono_Anna"],
    "Korean": ["Sohee"],
}

# Interview presets
INTERVIEW_PRESETS = {
    "interviewer_calm": {"speaker": "Ryan", "instruct": "Calm and professional tone, speaking at a moderate pace"},
    "interviewer_friendly": {"speaker": "Chelsie", "instruct": "Warm and friendly tone, encouraging"},
    "interviewee_nervous": {"speaker": "Aiden", "instruct": "Slightly nervous, speaking with some hesitation"},
    "interviewee_confident": {"speaker": "Ethan", "instruct": "Confident and clear, speaking with conviction"},
}

server = Server("qwen3-tts")


def get_model_path(model_type: str, size: str = "1.7B") -> Optional[str]:
    """Get the actual model path, handling HuggingFace cache structure."""
    model_map = {
        "custom": f"Qwen3-TTS-12Hz-{size}-CustomVoice-8bit",
        "design": f"Qwen3-TTS-12Hz-{size}-VoiceDesign-8bit",
        "clone": f"Qwen3-TTS-12Hz-{size}-Base-8bit",
    }

    folder_name = model_map.get(model_type)
    if not folder_name:
        return None

    full_path = os.path.join(MODELS_DIR, folder_name)
    if not os.path.exists(full_path):
        return None

    # Handle HuggingFace snapshot structure
    snapshots_dir = os.path.join(full_path, "snapshots")
    if os.path.exists(snapshots_dir):
        subfolders = [f for f in os.listdir(snapshots_dir) if not f.startswith('.')]
        if subfolders:
            return os.path.join(snapshots_dir, subfolders[0])

    return full_path


def run_tts_script(script_content: str) -> tuple[bool, str, Optional[str]]:
    """Run a Python script in the Qwen3 TTS environment."""
    script_path = os.path.join(QWEN3_TTS_PATH, f"_mcp_temp_{int(time.time())}.py")

    try:
        with open(script_path, "w") as f:
            f.write(script_content)

        result = subprocess.run(
            [VENV_PYTHON, script_path],
            cwd=QWEN3_TTS_PATH,
            capture_output=True,
            text=True,
            timeout=300,
            env={**os.environ, "TOKENIZERS_PARALLELISM": "false"}
        )

        success = result.returncode == 0
        output = result.stdout if success else result.stderr

        # Find generated audio file path from output
        audio_path = None
        for line in output.split('\n'):
            if line.startswith("OUTPUT_PATH:"):
                audio_path = line.replace("OUTPUT_PATH:", "").strip()
                break

        return success, output, audio_path

    finally:
        if os.path.exists(script_path):
            os.remove(script_path)


@server.list_tools()
async def list_tools():
    """List available TTS tools."""
    return [
        Tool(
            name="tts_speak",
            description="Generate speech from text using preset voices. Supports emotion and speed control. Auto-plays the generated audio.",
            inputSchema={
                "type": "object",
                "properties": {
                    "text": {"type": "string", "description": "Text to synthesize"},
                    "voice": {"type": "string", "description": "Voice name (Ryan, Chelsie, Vivian, Sohee, etc.) or interview preset (interviewer_calm, interviewer_friendly, etc.)"},
                    "instruct": {"type": "string", "description": "Emotion instruction (e.g., 'Excited and happy', 'Sad and slow')"},
                    "speed": {"type": "number", "description": "Speed multiplier (0.8=slow, 1.0=normal, 1.3=fast)", "default": 1.0},
                    "language": {"type": "string", "description": "Language (English, Chinese, Japanese, Korean)", "default": "English"},
                    "auto_play": {"type": "boolean", "description": "Automatically play audio after generation", "default": True},
                },
                "required": ["text"],
            },
        ),
        Tool(
            name="tts_design",
            description="Create custom voice from text description (e.g., 'deep British narrator', 'excited young woman')",
            inputSchema={
                "type": "object",
                "properties": {
                    "text": {"type": "string", "description": "Text to synthesize"},
                    "voice_description": {"type": "string", "description": "Natural language description of the desired voice"},
                    "auto_play": {"type": "boolean", "description": "Automatically play audio after generation", "default": True},
                },
                "required": ["text", "voice_description"],
            },
        ),
        Tool(
            name="tts_clone",
            description="Clone a voice from reference audio (5-10 seconds recommended)",
            inputSchema={
                "type": "object",
                "properties": {
                    "text": {"type": "string", "description": "Text to synthesize with cloned voice"},
                    "reference_audio": {"type": "string", "description": "Path to reference audio file"},
                    "reference_text": {"type": "string", "description": "Transcript of the reference audio (improves quality)"},
                    "auto_play": {"type": "boolean", "description": "Automatically play audio after generation", "default": True},
                },
                "required": ["text", "reference_audio"],
            },
        ),
        Tool(
            name="tts_voices",
            description="List available preset voices and saved voice clones",
            inputSchema={
                "type": "object",
                "properties": {},
            },
        ),
        Tool(
            name="tts_interview",
            description="Run interview mode - read questions from document with different voice personas",
            inputSchema={
                "type": "object",
                "properties": {
                    "questions": {
                        "type": "array",
                        "description": "List of questions with voice settings",
                        "items": {
                            "type": "object",
                            "properties": {
                                "text": {"type": "string"},
                                "voice": {"type": "string", "description": "Voice preset (interviewer_calm, interviewer_friendly, etc.)"},
                            },
                            "required": ["text"],
                        },
                    },
                    "wait_for_response": {"type": "boolean", "description": "Pause after each question for response", "default": True},
                },
                "required": ["questions"],
            },
        ),
    ]


@server.call_tool()
async def call_tool(name: str, arguments: dict):
    """Execute TTS tool."""

    if name == "tts_voices":
        # List available voices
        saved_voices = []
        if os.path.exists(VOICES_DIR):
            saved_voices = [f.replace(".wav", "") for f in os.listdir(VOICES_DIR) if f.endswith(".wav")]

        result = {
            "preset_voices": SPEAKERS,
            "interview_presets": list(INTERVIEW_PRESETS.keys()),
            "saved_clones": sorted(saved_voices),
        }
        return [TextContent(type="text", text=json.dumps(result, indent=2, ensure_ascii=False))]

    elif name == "tts_speak":
        text = arguments["text"]
        voice = arguments.get("voice", "Vivian")
        instruct = arguments.get("instruct", "Normal tone")
        speed = arguments.get("speed", 1.0)
        auto_play = arguments.get("auto_play", True)

        # Check for interview preset
        if voice in INTERVIEW_PRESETS:
            preset = INTERVIEW_PRESETS[voice]
            voice = preset["speaker"]
            if not arguments.get("instruct"):
                instruct = preset["instruct"]

        model_path = get_model_path("custom")
        if not model_path:
            return [TextContent(type="text", text="Error: CustomVoice model not found. Please download it first.")]

        timestamp = datetime.now().strftime("%H-%M-%S")
        output_dir = os.path.join(OUTPUT_DIR, "MCP")
        os.makedirs(output_dir, exist_ok=True)
        output_file = os.path.join(output_dir, f"{timestamp}_speak.wav")

        script = f'''
import os
import sys
import warnings
os.environ["TOKENIZERS_PARALLELISM"] = "false"
warnings.filterwarnings("ignore")

from mlx_audio.tts.utils import load_model
from mlx_audio.tts.generate import generate_audio
import shutil

model = load_model("{model_path}")
temp_dir = "temp_mcp_{int(time.time())}"
generate_audio(
    model=model,
    text="""{text}""",
    voice="{voice}",
    instruct="{instruct}",
    speed={speed},
    output_path=temp_dir
)

# Move output file
import os
src = os.path.join(temp_dir, "audio_000.wav")
if os.path.exists(src):
    shutil.move(src, "{output_file}")
    print("OUTPUT_PATH:{output_file}")
if os.path.exists(temp_dir):
    shutil.rmtree(temp_dir)
'''

        success, output, audio_path = run_tts_script(script)

        if success and audio_path and os.path.exists(audio_path):
            if auto_play:
                subprocess.run(["afplay", audio_path], check=False,
                             stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            return [TextContent(type="text", text=f"Generated: {audio_path}\nVoice: {voice}\nInstruct: {instruct}")]
        else:
            return [TextContent(type="text", text=f"Error generating speech:\n{output}")]

    elif name == "tts_design":
        text = arguments["text"]
        voice_description = arguments["voice_description"]
        auto_play = arguments.get("auto_play", True)

        model_path = get_model_path("design")
        if not model_path:
            return [TextContent(type="text", text="Error: VoiceDesign model not found. Please download it first.")]

        timestamp = datetime.now().strftime("%H-%M-%S")
        output_dir = os.path.join(OUTPUT_DIR, "MCP")
        os.makedirs(output_dir, exist_ok=True)
        output_file = os.path.join(output_dir, f"{timestamp}_design.wav")

        script = f'''
import os
import sys
import warnings
os.environ["TOKENIZERS_PARALLELISM"] = "false"
warnings.filterwarnings("ignore")

from mlx_audio.tts.utils import load_model
from mlx_audio.tts.generate import generate_audio
import shutil

model = load_model("{model_path}")
temp_dir = "temp_mcp_{int(time.time())}"
generate_audio(
    model=model,
    text="""{text}""",
    instruct="""{voice_description}""",
    output_path=temp_dir
)

import os
src = os.path.join(temp_dir, "audio_000.wav")
if os.path.exists(src):
    shutil.move(src, "{output_file}")
    print("OUTPUT_PATH:{output_file}")
if os.path.exists(temp_dir):
    shutil.rmtree(temp_dir)
'''

        success, output, audio_path = run_tts_script(script)

        if success and audio_path and os.path.exists(audio_path):
            if auto_play:
                subprocess.run(["afplay", audio_path], check=False,
                             stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            return [TextContent(type="text", text=f"Generated: {audio_path}\nVoice Design: {voice_description}")]
        else:
            return [TextContent(type="text", text=f"Error generating speech:\n{output}")]

    elif name == "tts_clone":
        text = arguments["text"]
        reference_audio = arguments["reference_audio"]
        reference_text = arguments.get("reference_text", ".")
        auto_play = arguments.get("auto_play", True)

        # Expand path
        reference_audio = os.path.expanduser(reference_audio)

        if not os.path.exists(reference_audio):
            return [TextContent(type="text", text=f"Error: Reference audio not found: {reference_audio}")]

        model_path = get_model_path("clone")
        if not model_path:
            return [TextContent(type="text", text="Error: Base model not found. Please download it first.")]

        timestamp = datetime.now().strftime("%H-%M-%S")
        output_dir = os.path.join(OUTPUT_DIR, "MCP")
        os.makedirs(output_dir, exist_ok=True)
        output_file = os.path.join(output_dir, f"{timestamp}_clone.wav")

        script = f'''
import os
import sys
import warnings
os.environ["TOKENIZERS_PARALLELISM"] = "false"
warnings.filterwarnings("ignore")

from mlx_audio.tts.utils import load_model
from mlx_audio.tts.generate import generate_audio
import shutil

model = load_model("{model_path}")
temp_dir = "temp_mcp_{int(time.time())}"
generate_audio(
    model=model,
    text="""{text}""",
    ref_audio="{reference_audio}",
    ref_text="""{reference_text}""",
    output_path=temp_dir
)

import os
src = os.path.join(temp_dir, "audio_000.wav")
if os.path.exists(src):
    shutil.move(src, "{output_file}")
    print("OUTPUT_PATH:{output_file}")
if os.path.exists(temp_dir):
    shutil.rmtree(temp_dir)
'''

        success, output, audio_path = run_tts_script(script)

        if success and audio_path and os.path.exists(audio_path):
            if auto_play:
                subprocess.run(["afplay", audio_path], check=False,
                             stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            return [TextContent(type="text", text=f"Generated: {audio_path}\nCloned from: {reference_audio}")]
        else:
            return [TextContent(type="text", text=f"Error generating speech:\n{output}")]

    elif name == "tts_interview":
        questions = arguments["questions"]
        wait_for_response = arguments.get("wait_for_response", True)

        results = []
        for i, q in enumerate(questions):
            text = q["text"]
            voice = q.get("voice", "interviewer_calm")

            # Use tts_speak internally
            speak_result = await call_tool("tts_speak", {
                "text": text,
                "voice": voice,
                "auto_play": True,
            })

            results.append(f"Q{i+1}: {text[:50]}... - {speak_result[0].text}")

            if wait_for_response and i < len(questions) - 1:
                # Signal that we're waiting for response
                results.append("(Waiting for response...)")

        return [TextContent(type="text", text="\n".join(results))]

    return [TextContent(type="text", text=f"Unknown tool: {name}")]


async def main():
    """Run the MCP server."""
    async with stdio_server() as (read_stream, write_stream):
        await server.run(read_stream, write_stream, server.create_initialization_options())


def main_sync():
    """Synchronous entry point."""
    import asyncio
    asyncio.run(main())


if __name__ == "__main__":
    main_sync()
