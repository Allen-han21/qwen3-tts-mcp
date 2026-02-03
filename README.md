# Qwen3 TTS MCP Server

Claude Code에서 Qwen3 TTS를 사용할 수 있는 MCP (Model Context Protocol) 서버입니다.

## Features

- **tts_speak**: 프리셋 음성으로 텍스트를 음성으로 변환 (감정/속도 조절 가능)
- **tts_design**: 텍스트 설명으로 커스텀 음성 생성 ("차분한 영국 내레이터" 등)
- **tts_clone**: 레퍼런스 오디오로 음성 복제 (5-10초 권장)
- **tts_voices**: 사용 가능한 음성 목록 조회
- **tts_interview**: 인터뷰 모드 - 질문을 다른 음성으로 읽기

## Prerequisites

이 MCP 서버를 사용하려면 먼저 **Qwen3 TTS 엔진**이 설치되어 있어야 합니다.

### 1. Qwen3 TTS 설치

```bash
# Clone the TTS engine
git clone https://github.com/kapi2800/qwen3-tts-apple-silicon.git ~/Dev/tools/qwen3-tts
cd ~/Dev/tools/qwen3-tts

# Setup Python environment
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt

# Install ffmpeg (required for audio conversion)
brew install ffmpeg
```

### 2. 모델 다운로드

HuggingFace에서 모델을 다운로드하여 `models/` 폴더에 저장합니다:

| Model | Use Case | Download |
|-------|----------|----------|
| CustomVoice | 프리셋 음성 + 감정 조절 | [Download](https://huggingface.co/mlx-community/Qwen3-TTS-12Hz-1.7B-CustomVoice-8bit) |
| VoiceDesign | 텍스트 설명으로 음성 생성 | [Download](https://huggingface.co/mlx-community/Qwen3-TTS-12Hz-1.7B-VoiceDesign-8bit) |
| Base | 음성 복제 | [Download](https://huggingface.co/mlx-community/Qwen3-TTS-12Hz-1.7B-Base-8bit) |

```
~/Dev/tools/qwen3-tts/models/
├── Qwen3-TTS-12Hz-1.7B-CustomVoice-8bit/
├── Qwen3-TTS-12Hz-1.7B-VoiceDesign-8bit/
└── Qwen3-TTS-12Hz-1.7B-Base-8bit/
```

## Installation

### 1. Clone this repository

```bash
git clone https://github.com/Allen-han21/qwen3-tts-mcp.git
cd qwen3-tts-mcp
```

### 2. Setup Python environment

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -e .
```

### 3. Configure Claude Code

`~/.claude/settings.json`에 MCP 서버 추가:

```json
{
  "mcpServers": {
    "qwen3-tts": {
      "command": "/path/to/qwen3-tts-mcp/.venv/bin/python",
      "args": ["-m", "qwen3_tts_mcp.server"],
      "env": {
        "QWEN3_TTS_PATH": "/Users/YOUR_USERNAME/Dev/tools/qwen3-tts"
      }
    }
  }
}
```

## Usage

Claude Code에서 다음과 같이 사용합니다:

### 기본 음성 합성

```
tts_speak으로 "안녕하세요" 읽어줘
```

### 음성 설정

```
tts_speak으로 "오늘 날씨가 좋네요" Sohee 목소리로 읽어줘 (한국어)
```

### 감정 조절

```
tts_speak으로 "정말 기쁩니다!" 신나는 목소리로 읽어줘
```

### 커스텀 음성 생성

```
tts_design으로 "차분한 남성 내레이터" 목소리로 "오늘의 뉴스입니다" 읽어줘
```

### 음성 복제

```
tts_clone으로 ~/reference.wav 파일의 목소리로 "안녕하세요" 읽어줘
```

## Available Voices

### Preset Speakers

| Language | Speakers |
|----------|----------|
| English | Ryan, Aiden, Ethan, Chelsie, Serena, Vivian |
| Chinese | Vivian, Serena, Uncle_Fu, Dylan, Eric |
| Japanese | Ono_Anna |
| Korean | Sohee |

### Interview Presets

- `interviewer_calm`: 차분하고 전문적인 면접관
- `interviewer_friendly`: 따뜻하고 친근한 면접관
- `interviewee_nervous`: 약간 긴장한 면접자
- `interviewee_confident`: 자신감 있는 면접자

## Performance

M4 MacBook Air (36GB RAM) 기준:

| Metric | Value |
|--------|-------|
| Real-time Factor | ~1.4x |
| Peak Memory | ~6.8GB |
| Tokens/sec | ~21 |

## Requirements

- macOS with Apple Silicon (M1/M2/M3/M4)
- Python 3.10+
- Qwen3 TTS engine installed
- RAM: ~6GB (1.7B models)

## License

MIT

## Related Projects

- [Qwen3-TTS](https://github.com/QwenLM/Qwen3-TTS) - Original Qwen3-TTS by Alibaba
- [MLX Audio](https://github.com/Blaizzy/mlx-audio) - MLX framework for audio models
- [qwen3-tts-apple-silicon](https://github.com/kapi2800/qwen3-tts-apple-silicon) - TTS CLI for Mac
