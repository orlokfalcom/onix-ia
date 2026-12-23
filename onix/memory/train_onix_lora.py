#!/usr/bin/env python3
"""
Script de Fine-Tuning LoRA/QLoRA da ONIX v5.0 (gerado por lora_finetune_pipeline.py)

Requisitos opcionais (somente para executar o treino em GPU/CPU):
  pip install torch transformers datasets peft trl accelerate
"""
from pathlib import Path

BASE_MODEL = "Qwen/Qwen2.5-3B-Instruct"
DATASET_PATH = Path("onix_lora_dataset_chatml.jsonl")
OUTPUT_DIR = Path("onix_lora_adapter_v5")

def main() -> None:
    from datasets import load_dataset
    from peft import LoraConfig
    from transformers import AutoModelForCausalLM, AutoTokenizer
    from trl import SFTConfig, SFTTrainer

    ds = load_dataset("json", data_files=str(DATASET_PATH), split="train")
    tok = AutoTokenizer.from_pretrained(BASE_MODEL)
    if tok.pad_token is None:
        tok.pad_token = tok.eos_token

    model = AutoModelForCausalLM.from_pretrained(BASE_MODEL, device_map="auto")
    lora_cfg = LoraConfig(
        r=16,
        lora_alpha=32,
        lora_dropout=0.05,
        bias="none",
        task_type="CAUSAL_LM",
        target_modules=["q_proj", "k_proj", "v_proj", "o_proj"],
    )
    train_cfg = SFTConfig(
        output_dir=str(OUTPUT_DIR),
        num_train_epochs=2,
        per_device_train_batch_size=2,
        gradient_accumulation_steps=4,
        learning_rate=2e-4,
        logging_steps=10,
        save_strategy="epoch",
    )
    trainer = SFTTrainer(
        model=model,
        processing_class=tok,
        train_dataset=ds,
        peft_config=lora_cfg,
        args=train_cfg,
    )
    trainer.train()
    trainer.save_model(str(OUTPUT_DIR))
    print(f"Adaptador LoRA salvo em: {OUTPUT_DIR}")

if __name__ == "__main__":
    main()
