"""Windows x64, Python 3.11+, standard library. install = network; serve = offline."""
import argparse
import hashlib
import os
from pathlib import Path
import shutil
import subprocess
import urllib.request
import zipfile

CACHE = Path(os.environ['LOCALAPPDATA']) / 'ApprescatesBuilder'
HF = 'https://huggingface.co/Qwen/Qwen2.5-1.5B-Instruct-GGUF/resolve/91cad51170dc346986eccefdc2dd33a9da36ead9/'
ASSETS = {
    'qwen.gguf': (HF + 'qwen2.5-1.5b-instruct-q4_k_m.gguf', '6a1a2eb6d15622bf3c96857206351ba97e1af16c30d7a74ee38970e434e9407e'),
    'llama.zip': ('https://github.com/ggml-org/llama.cpp/releases/download/b8123/llama-b8123-bin-win-cpu-x64.zip', 'eb3b2dcc20d240453f97ead7c586693a99f337f29714af4d89b10934786f6216'),
    'Qwen-LICENSE.txt': (HF + 'LICENSE', '832dd9e00a68dd83b3c3fb9f5588dad7dcf337a0db50f7d9483f310cd292e92e'),
    'llama-LICENSE.txt': ('https://raw.githubusercontent.com/ggml-org/llama.cpp/b8123/LICENSE', '94f29bbed6a22c35b992c5c6ebf0e7c92f13b836b90f36f461c9cf2f0f1d010d'),
}


def matches(path, expected):
    if not path.is_file():
        return False
    with path.open('rb') as source:
        return hashlib.file_digest(source, 'sha256').hexdigest() == expected


def install():
    CACHE.mkdir(parents=True, exist_ok=True)
    for name, (url, digest) in ASSETS.items():
        target, partial = CACHE / name, CACHE / (name + '.part')
        if not matches(target, digest):
            if not matches(partial, digest):
                with urllib.request.urlopen(url, timeout=90) as src, partial.open('wb') as dst:
                    shutil.copyfileobj(src, dst, 1048576)
                if not matches(partial, digest):
                    raise SystemExit('SHA-256 incorrecto: ' + name)
            partial.replace(target)
        print(name, digest)
    with zipfile.ZipFile(CACHE / 'llama.zip') as archive:
        archive.extractall(CACHE / 'b8123')  # fixed SHA-256 archive only


def serve():
    executable, = (CACHE / 'b8123').rglob('llama-server.exe')
    env = {k: os.environ[k] for k in ('SystemRoot', 'WINDIR', 'TEMP', 'TMP', 'LOCALAPPDATA') if k in os.environ}
    env['PATH'] = str(Path(env['SystemRoot']) / 'System32')
    cmd = [str(executable), '-m', str(CACHE / 'qwen.gguf'), '--alias', 'apprescates-qwen', '--host', '127.0.0.1', '--port', '18765', '-c', '4096', '-np', '1', '-t', '4', '-ngl', '0', '--offline', '--no-webui', '--log-disable']
    # Do not persist prompts or outputs in logs. Occupied port / missing DLLs return nonzero.
    raise SystemExit(subprocess.run(cmd, cwd=executable.parent, env=env, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL).returncode)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('command', choices=['install', 'serve'])
    args = parser.parse_args()
    (install if args.command == 'install' else serve)()
