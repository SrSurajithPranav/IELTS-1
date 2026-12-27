# Listening audio assets

Place licensed, section-specific recordings in this directory using stable names such as `section-1.mp3` through `section-4.mp3`. Only add recordings that the project is licensed to use.

For each section in `data/curated_ielts_bank.json`, set its `audio_url` to `/audio/listening/section-N.mp3`. The practice API includes that section URL on each associated question. The student player uses the browser's native audio controls, and the transcript remains hidden until submission.

No recordings are currently included. Until licensed recordings are added, the Listening page identifies each section as requiring authentic audio. Text-to-speech is not used as examination audio.
