import numpy as np
from scipy.io import wavfile
from scipy import signal
import sounddevice as sd
import time
import os
from pathlib import Path # Importa Path para manipulação robusta de caminhos
import struct # Necessário para save_wav com o módulo wave
import wave # Necessário para save_wav com o módulo wave
from typing import Iterable, List # Necessário para type hints

# --- Configurações de Áudio Globais ---
# Taxa de amostragem em Hertz (qualidade do áudio, 44100 é padrão de CD)
SAMPLE_RATE = 44100
# Duração padrão dos sons gerados em segundos
DEFAULT_DURATION = 0.5
# Volume mestre (0.0 a 1.0)
MASTER_VOLUME = 0.8 # Ajustado de 0.5 para 0.8 para um volume mais audível
# Frequência base para o kick drum
KICK_FREQUENCY = 50
# Frequência base para o snare drum
SNARE_FREQUENCY = 200
# Duração dos sons de bateria
DRUM_DURATION = 0.2

# =====================
# Utilidades de Áudio (mantidas do seu código, com pequena correção no normalize_mix)
# =====================

def _float_to_int16(audio: np.ndarray) -> np.ndarray:
    """Converte float32 [-1,1] em PCM int16."""
    if audio.size == 0:
        return np.zeros(0, dtype=np.int16)
    max_abs = float(np.max(np.abs(audio)))
    if max_abs == 0.0 or not np.isfinite(max_abs):
        return np.zeros_like(audio, dtype=np.int16)
    scaled = np.clip(audio / max_abs, -1.0, 1.0) * 32767.0
    return scaled.astype(np.int16)


def save_wav(path: Path, audio: np.ndarray, sample_rate: int = SAMPLE_RATE) -> None:
    """Salva um array float32 [-1,1] como WAV PCM16."""
    path.parent.mkdir(parents=True, exist_ok=True)
    pcm = _float_to_int16(audio)
    with wave.open(str(path), "wb") as wf:
        wf.setnchannels(1)  # mono
        wf.setsampwidth(2)  # 16-bit
        wf.setframerate(sample_rate)
        wf.writeframes(pcm.tobytes())


def normalize_mix(buffers: List[np.ndarray], target: float = MASTER_VOLUME) -> np.ndarray:
    """Soma vários buffers e normaliza para evitar clipping."""
    if not buffers:
        return np.zeros(0, dtype=np.float32)

    # Encontra o maior comprimento para o buffer de mixagem
    length = 0
    for b in buffers:
        if b.size > length:
            length = b.size

    mix = np.zeros(length, dtype=np.float32)
    for b in buffers:
        # Garante que o buffer não exceda o comprimento da mixagem ao somar
        mix[: len(b)] += b

    peak = float(np.max(np.abs(mix))) if mix.size else 0.0

    # Normaliza apenas se houver áudio e um pico válido
    if peak > 0 and np.isfinite(peak):
        return (mix / peak * target).astype(np.float32)
    else:
        return mix # Retorna mix sem alteração se não houver pico para normalizar


# =====================
# Osciladores & Envelopes (mantidos do seu código)
# =====================

def osc_sine(freq: float, duration: float) -> np.ndarray:
    t = np.linspace(0, duration, int(SAMPLE_RATE * duration), endpoint=False)
    return np.sin(2 * np.pi * freq * t).astype(np.float32)


def osc_square(freq: float, duration: float) -> np.ndarray:
    t = np.linspace(0, duration, int(SAMPLE_RATE * duration), endpoint=False)
    return np.sign(np.sin(2 * np.pi * freq * t)).astype(np.float32)


def osc_saw(freq: float, duration: float) -> np.ndarray:
    n = int(SAMPLE_RATE * duration)
    t = np.arange(n, dtype=np.float32) / SAMPLE_RATE
    # rampa de -1 a 1
    frac = (freq * t) % 1.0
    return (2.0 * frac - 1.0).astype(np.float32)


def osc_triangle(freq: float, duration: float) -> np.ndarray:
    # tri = 2*abs(2*((t/T) - floor((t/T)+0.5))) - 1
    n = int(SAMPLE_RATE * duration)
    t = np.arange(n, dtype=np.float32) / SAMPLE_RATE
    frac = (freq * t) % 1.0
    tri = 2.0 * np.abs(2.0 * (frac - np.floor(frac + 0.5))) - 1.0
    return tri.astype(np.float32)


def noise_white(duration: float) -> np.ndarray:
    n = int(SAMPLE_RATE * duration)
    return (np.random.rand(n).astype(np.float32) * 2.0 - 1.0)


def adsr(duration: float, a: float, d: float, s_level: float, r: float) -> np.ndarray:
    """Envelope ADSR simples (segundos)."""
    n = int(SAMPLE_RATE * duration)
    env = np.zeros(n, dtype=np.float32)
    a_n = int(a * SAMPLE_RATE)
    d_n = int(d * SAMPLE_RATE)
    r_n = int(r * SAMPLE_RATE)
    # ataque
    idx = 0
    if a_n > 0:
        env[:a_n] = np.linspace(0.0, 1.0, a_n, endpoint=False)
        idx = a_n
    # decay
    if d_n > 0 and idx + d_n <= n:
        env[idx:idx + d_n] = np.linspace(1.0, s_level, d_n, endpoint=False)
        idx += d_n
    # sustain
    sustain_end = max(0, n - r_n)
    if sustain_end > idx:
        env[idx:sustain_end] = s_level
        idx = sustain_end
    # release
    if r_n > 0 and idx < n:
        env[idx:] = np.linspace(s_level, 0.0, n - idx, endpoint=False)
    return env


# =====================
# Notas e afinação (mantidas do seu código)
# =====================
A4 = 440.0

NOTE_FREQUENCIES = {}

_note_names = ["C", "C#", "D", "D#", "E", "F", "F#", "G", "G#", "A", "A#", "B"]
for octave in range(1, 8):
    for i, name in enumerate(_note_names):
        note_index_from_A4 = (octave - 4) * 12 + (i - 9)
        freq = A4 * (2.0 ** (note_index_from_A4 / 12.0))
        NOTE_FREQUENCIES[f"{name}{octave}"] = float(freq)


# =====================
# Geradores de Bateria/SFX (mantidos do seu código)
# =====================

def generate_kick(duration: float = DRUM_DURATION, start_freq: float = 100.0, decay: float = 0.08, vol: float = 1.0) -> np.ndarray:
    t = np.linspace(0, duration, int(SAMPLE_RATE * duration), endpoint=False)
    freq_t = start_freq * np.exp(-t / max(decay, 1e-3))
    phase = 2 * np.pi * np.cumsum(freq_t) / SAMPLE_RATE
    wave_ = np.sin(phase)
    env = np.exp(-t / (duration * 0.4))
    return (wave_ * env * vol).astype(np.float32)


def generate_snare(duration: float = DRUM_DURATION, tone_freq: float = 180.0, noise_amt: float = 0.7, vol: float = 1.0) -> np.ndarray:
    t = np.linspace(0, duration, int(SAMPLE_RATE * duration), endpoint=False)
    tone = osc_sine(tone_freq, duration)
    rustle = noise_white(duration)
    env = np.exp(-t / (duration * 0.25))
    sn = (tone * (1.0 - noise_amt) + rustle * noise_amt) * env
    return (sn * vol).astype(np.float32)


def generate_explosion(duration: float = 1.2, vol: float = 1.0) -> np.ndarray:
    t = np.linspace(0, duration, int(SAMPLE_RATE * duration), endpoint=False)
    impact = noise_white(duration) * np.exp(-t / 0.12)
    f0, f1 = 180.0, 32.0
    freq_t = np.linspace(f0, f1, impact.size)
    phase = 2 * np.pi * np.cumsum(freq_t) / SAMPLE_RATE
    body = np.sin(phase) * np.exp(-t / 0.25)
    mix = 0.7 * impact + 0.3 * body
    env = np.exp(-t / (duration * 0.35))
    return (mix * env * vol).astype(np.float32)


def generate_gunshot(duration: float = 0.35, vol: float = 1.0) -> np.ndarray:
    t = np.linspace(0, duration, int(SAMPLE_RATE * duration), endpoint=False)
    burst = noise_white(duration) * np.exp(-t / 0.04)
    click_dur = min(0.008, duration)
    click = osc_sine(5000.0, click_dur) * np.exp(-np.linspace(0, click_dur, int(SAMPLE_RATE * click_dur), endpoint=False) / 0.003)
    gun = np.copy(burst)
    gun[: click.size] += 0.8 * click
    env = np.exp(-t / (duration * 0.12))
    return (gun * env * vol).astype(np.float32)


def generate_whoosh(duration: float = 0.9, start_freq: float = 300.0, end_freq: float = 5000.0, vol: float = 1.0) -> np.ndarray:
    t = np.linspace(0, duration, int(SAMPLE_RATE * duration), endpoint=False)
    base = noise_white(duration) * 0.4
    freq_t = np.linspace(start_freq, end_freq, base.size)
    phase = 2 * np.pi * np.cumsum(freq_t) / SAMPLE_RATE
    sweep = np.sin(phase)
    whoosh = 0.3 * base + 0.7 * sweep
    a, r = 0.1, 0.25
    env = np.ones_like(t)
    a_n, r_n = int(a * SAMPLE_RATE), int(r * SAMPLE_RATE)
    if a_n > 0:
        env[:a_n] = np.linspace(0, 1, a_n, endpoint=False)
    if r_n > 0:
        env[-r_n:] = np.linspace(1, 0, r_n, endpoint=False)
    return (whoosh * env * vol).astype(np.float32)


# =====================
# Composição de Músicas (mantidas do seu código, com pequena correção no _place)
# =====================

def _place(buffer: np.ndarray, target: np.ndarray, start_sample: int) -> None:
    """Coloca um buffer de áudio em um target_array maior."""
    if buffer.size == 0 or target.size == 0:
        return # Nada para colocar ou lugar para colocar

    start_sample = max(0, start_sample) # Garante que o start_sample não seja negativo
    end_sample_buffer = buffer.size
    end_sample_target = target.size

    # Calcula os índices de corte para ambos os arrays
    copy_start_on_buffer = 0
    copy_start_on_target = start_sample

    copy_end_on_buffer = end_sample_buffer
    copy_end_on_target = start_sample + end_sample_buffer

    # Ajusta se o som exceder o final do target
    if copy_end_on_target > end_sample_target:
        copy_end_on_buffer = end_sample_buffer - (copy_end_on_target - end_sample_target)
        copy_end_on_target = end_sample_target

    # Ajusta se o som começar fora do target (ou antes do início)
    if copy_start_on_target >= end_sample_target: # Começa depois do fim do target
        return

    # Realiza a soma do buffer no target
    target[copy_start_on_target:copy_end_on_target] += buffer[copy_start_on_buffer:copy_end_on_buffer]


def compose_electronic_music(bpm: int = 120, total_bars: int = 4) -> np.ndarray:
    q = 60.0 / bpm
    bar = 4 * q
    total = int(total_bars * bar * SAMPLE_RATE)
    mix = np.zeros(total, dtype=np.float32)

    # bateria 4-on-the-floor
    k = generate_kick(DRUM_DURATION, start_freq=90, vol=0.9)
    s = generate_snare(DRUM_DURATION, tone_freq=200, noise_amt=0.6, vol=0.6)
    for b in range(total_bars):
        t0 = b * bar
        # kick nos tempos 1 e 3
        for beat in [0.0, 2.0]:
            _place(k, mix, int((t0 + beat * q) * SAMPLE_RATE))
        # snare nos tempos 2 e 4
        for beat in [1.0, 3.0]:
            _place(s, mix, int((t0 + beat * q) * SAMPLE_RATE))

    # lead simples (C-E-G-C)
    notes = ["C4", "E4", "G4", "C5"]
    for b in range(total_bars):
        for i, nname in enumerate(notes):
            f = NOTE_FREQUENCIES[nname]
            note = osc_square(f, q) * adsr(q, 0.01, 0.08, 0.7, 0.12)
            _place(note * 0.4, mix, int((b * bar + i * q) * SAMPLE_RATE))

    # efeitos (removidos daqui para serem gerados e salvos no __main__)
    # _place(generate_explosion(1.2, 0.6), mix, int((1 * bar) * SAMPLE_RATE))
    # _place(generate_gunshot(0.45, 0.8), mix, int((2 * bar + 1.5 * q) * SAMPLE_RATE))
    # _place(generate_whoosh(1.0, 200, 4000, 0.7), mix, int((total_bars * bar - 1.0) * SAMPLE_RATE))

    return normalize_mix([mix])


def compose_suspense_music(bpm: int = 80, total_bars: int = 8) -> np.ndarray:
    q = 60.0 / bpm
    bar = 4 * q
    total = int(total_bars * bar * SAMPLE_RATE)
    mix = np.zeros(total, dtype=np.float32)

    # drone grave
    drone_f = NOTE_FREQUENCIES["C2"]
    drone = osc_sine(drone_f, total_bars * bar) * 0.25
    _place(drone, mix, 0)

    # notas esparsas/dissonantes
    pattern = [("C3", 0.5), (None, 0.5), ("D3", 0.5), (None, 1.0),
               ("G3", 0.5), (None, 0.5), ("G#3", 0.5), (None, 1.5)]
    for b in range(total_bars):
        tbar = b * bar
        tpos = 0.0
        for name, beats in pattern:
            dur = beats * q
            if name:
                f = NOTE_FREQUENCIES[name]
                tone = osc_triangle(f, dur) * adsr(dur, 0.01, 0.2, 0.6, 0.2) * 0.35
                _place(tone, mix, int((tbar + tpos) * SAMPLE_RATE))
            tpos += dur

    # percussão mínima
    for b in range(total_bars):
        tbar = b * bar
        if b % 2 == 0:
            _place(generate_kick(DRUM_DURATION * 1.2, 60, 0.12, 0.5), mix, int(tbar * SAMPLE_RATE))
        if b % 4 == 0 and b > 0:
            _place(generate_snare(DRUM_DURATION * 0.8, 220, 0.8, 0.25), mix, int((tbar + 2 * q) * SAMPLE_RATE))

    # whoosh ambiente no meio
    mid = (total_bars / 2.0) * bar
    _place(generate_whoosh(2.0, 100, 1200, 0.3), mix, int(mid * SAMPLE_RATE))

    return normalize_mix([mix])


def compose_combat_music(bpm: int = 140, total_bars: int = 8) -> np.ndarray:
    q = 60.0 / bpm
    bar = 4 * q
    total = int(total_bars * bar * SAMPLE_RATE)
    mix = np.zeros(total, dtype=np.float32)

    # bateria agressiva
    k = generate_kick(DRUM_DURATION * 0.8, 95, 0.06, 0.95)
    s = generate_snare(DRUM_DURATION * 0.7, 220, 0.6, 0.85)
    for b in range(total_bars):
        t0 = b * bar
        # kicks em 1, 1.5, 2.5, 3
        for beat in [0.0, 0.5, 2.5, 3.0]:
            _place(k, mix, int((t0 + beat * q) * SAMPLE_RATE))
        # snares em 2 e 4
        for beat in [1.0, 3.0]:
            _place(s, mix, int((t0 + beat * q) * SAMPLE_RATE))

    # arpejo agressivo (menor/dissonante)
    melody = ["C4", "G3", "A#3", "D4", "G3", "C4", "G#3", "E4"]
    step = q / 2.0  # colcheias
    for b in range(total_bars):
        t0 = b * bar
        for i, name in enumerate(melody):
            f = NOTE_FREQUENCIES[name]
            dur = step
            lead = osc_saw(f, dur) * adsr(dur, 0.005, 0.06, 0.5, 0.08) * 0.55
            _place(lead, mix, int((t0 + i * step) * SAMPLE_RATE))

    # SFX ocasionais
    rng = np.random.default_rng(1234)
    for b in range(total_bars):
        t0 = b * bar
        if rng.random() < 0.35:
            shot = generate_gunshot(0.4, 0.75)
            offset = float(rng.uniform(0, max(1e-3, bar - shot.size / SAMPLE_RATE)))
            _place(shot, mix, int((t0 + offset) * SAMPLE_RATE))
        if b % 2 == 0 and b > 0:
            _place(generate_explosion(1.0, 0.55), mix, int(t0 * SAMPLE_RATE))

    return normalize_mix([mix])


# =====================
# Execução direta (gera arquivos)
# =====================
if __name__ == "__main__":
    # CORREÇÃO AQUI: Define o diretório de saída na pasta de documentos do usuário
    # Isso evita problemas de permissão ou de "diretório atual" inesperado.
    output_base_folder = Path.home() / 'Documentos' / 'MusicasESFXGerados'
    # Usamos 'Documentos' para sistemas em português. Se o seu for 'Documents', mude aqui.

    # Agora o 'out_dir' aponta para onde os arquivos serão salvos.
    # É bom ter uma subpasta dentro da base, para manter tudo organizado.
    out_dir = output_base_folder

    # Cria o diretório (e os pais, se necessário) de forma segura
    try:
        out_dir.mkdir(parents=True, exist_ok=True)
        print(f"Diretório de saída: {out_dir.resolve()}")
    except Exception as e:
        print(f"ERRO CRÍTICO: Não foi possível criar o diretório '{out_dir}': {e}")
        print("Por favor, verifique as permissões de escrita para a sua pasta 'Documentos' ou o caminho.")
        # Se não puder criar o diretório específico, tenta o diretório do script como fallback
        out_dir = Path("./fallback_audio_output")
        try:
            out_dir.mkdir(parents=True, exist_ok=True)
            print(f"Usando diretório de fallback: {out_dir.resolve()}")
        except Exception as e_fallback:
            print(f"ERRO CRÍTICO: Não foi possível criar o diretório de fallback '{out_dir}': {e_fallback}")
            print("Não será possível salvar os arquivos de áudio.")
            exit() # Sai do script se não conseguir salvar

    print("\nGerando SFX individuais...")
    sfx = {
        "kick.wav": generate_kick(vol=1.0), # Garante volume total para arquivos individuais
        "snare.wav": generate_snare(vol=1.0),
        "explosion.wav": generate_explosion(vol=1.0),
        "gunshot.wav": generate_gunshot(vol=1.0),
        "whoosh.wav": generate_whoosh(vol=1.0),
    }
    for name, buf in sfx.items():
        save_wav(out_dir / name, buf)
        print(f"✓ {name}")

    print("\nGerando músicas completas...")
    musics = {
        "musica_eletronica_120bpm_4bars.wav": compose_electronic_music(120, 4),
        "musica_suspense_80bpm_8bars.wav": compose_suspense_music(80, 8),
        "musica_combate_140bpm_8bars.wav": compose_combat_music(140, 8),
    }
    for name, buf in musics.items():
        save_wav(out_dir / name, buf)
        print(f"✓ {name}")

    print(f"\nTodos os arquivos foram gerados com sucesso em: {out_dir.resolve()}")
    print("Arquivos salvos:")
    for f in sorted(out_dir.glob('*.wav')):
        print(f" - {f.name}")
