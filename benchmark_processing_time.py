import time
import csv
import torch
import whisper
from transformers import (
    M2M100ForConditionalGeneration,
    M2M100Tokenizer
)

device = "cuda" if torch.cuda.is_available() else "cpu"
print("Execution device:", device)

def now():
    if device == "cuda":
        torch.cuda.synchronize()
    return time.perf_counter()

start = now()
asr_model = whisper.load_model("tiny", device=device)
asr_load_time = now() - start

start = now()
tokenizer = M2M100Tokenizer.from_pretrained(
    "facebook/m2m100_418M"
)
model = M2M100ForConditionalGeneration.from_pretrained(
    "facebook/m2m100_418M"
).to(device).eval()
translation_load_time = now() - start

languages = {
    "Chinese": "zh",
    "Spanish": "es",
    "French": "fr",
    "Russian": "ru",
    "Arabic": "ar"
}

rows = []

for trial in range(1, 4):
    print(f"\nTrial {trial}/3")

    start = now()
    result = asr_model.transcribe(
        "guard_test.wav",
        language="en",
        fp16=False
    )
    asr_time = now() - start
    text = result["text"].strip()

    for language, code in languages.items():
        start = now()
        tokenizer.src_lang = "en"
        inputs = tokenizer(
            text, return_tensors="pt"
        ).to(device)

        with torch.inference_mode():
            outputs = model.generate(
                **inputs,
                forced_bos_token_id=tokenizer.get_lang_id(code),
                max_new_tokens=100
            )

        translation = tokenizer.decode(
            outputs[0], skip_special_tokens=True
        )
        translation_time = now() - start
        total_time = asr_time + translation_time

        rows.append({
            "trial": trial,
            "language": language,
            "device": device,
            "asr_seconds": round(asr_time, 4),
            "translation_seconds": round(translation_time, 4),
            "total_seconds": round(total_time, 4),
            "source_text": text,
            "translation": translation
        })

        print(f"{language}: {total_time:.2f} seconds")

with open(
    "processing_time_results.csv",
    "w", newline="", encoding="utf-8-sig"
) as f:
    writer = csv.DictWriter(f, fieldnames=rows[0].keys())
    writer.writeheader()
    writer.writerows(rows)

print("\n=== BENCHMARK SUMMARY ===")
print(f"Device: {device}")
print(f"Whisper loading: {asr_load_time:.2f}s")
print(f"M2M100 loading: {translation_load_time:.2f}s")

for language in languages:
    subset = [r for r in rows if r["language"] == language]
    avg = sum(r["total_seconds"] for r in subset) / len(subset)
    print(f"{language}: Average {avg:.2f}s")

print("SUCCESS: Benchmark completed!")
print("Results saved to processing_time_results.csv")
