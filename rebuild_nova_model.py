"""
rebuild_nova_model.py
Run this whenever nova_prompt.txt is updated to rebake it into the Ollama model.
Usage: python rebuild_nova_model.py
"""
import subprocess, pathlib, sys

BASE = pathlib.Path(__file__).parent
PROMPT = BASE / "nova_prompt.txt"
MODELFILE = BASE / "Modelfile"

prompt = PROMPT.read_text(encoding="utf-8")
# Escape triple-quotes so they don't break the heredoc
prompt_escaped = prompt.replace('"""', r'\"\"\"')

modelfile = (
    "FROM qwen2.5:72b\n\n"
    'SYSTEM """\n'
    + prompt_escaped +
    '\n"""\n\n'
    "PARAMETER temperature 0.7\n"
    "PARAMETER num_ctx 65536\n"
)

MODELFILE.write_text(modelfile, encoding="utf-8")
print(f"Modelfile written: {len(modelfile):,} chars")

result = subprocess.run(["ollama", "create", "nova", "-f", str(MODELFILE)], capture_output=False)
if "success" in (result.stdout or ""):
    print("Model rebuilt successfully.")
else:
    print("Check output above for success/failure.")
