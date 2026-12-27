set -eu
cd ~/drive
test -x ai-env/bin/python || uv venv --python 3.12 ai-env
uv pip install -q --python ai-env/bin/python 'model2vec==0.13.0'
mkdir -p embed
for f in config.json tokenizer.json model.safetensors;do
 curl -fsSL --retry 2 "https://huggingface.co/minishlab/potion-base-8M/resolve/bf8b056651a2c21b8d2565580b8569da283cab23/$f" -o embed/$f
done
ai-env/bin/python -c "from model2vec import StaticModel; print(StaticModel.from_pretrained('embed').encode(['test']).shape)"
