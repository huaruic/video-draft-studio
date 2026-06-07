# ASR Benchmark Plan

The product is Chinese-first with occasional English terms. ASR quality should be evaluated before choosing a default provider for real users.

## Candidate Providers

- `qwen`: Qwen3-ASR-0.6B local adapter
- `qwen_command`: custom command adapter
- `faster_whisper`: Whisper CLI adapter
- Cloud ASR providers can be added later as quality references

## Sample Set

Use 3-5 real-but-shareable clips, each 3-5 minutes:

- Clear Mandarin speech
- Mandarin with English technical terms
- Fast speech
- Noisy recording
- Product names, people names, and platform terms

## Metrics

- Chinese character error rate
- English term preservation
- Proper noun accuracy
- Punctuation and segmentation quality
- Processing speed
- Local resource use
- Ease of downstream cleanup

## Decision Rule

Choose the provider that reduces manual correction time for content operators, not the provider with the most impressive demo transcript.
