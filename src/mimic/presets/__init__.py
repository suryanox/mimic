"""Preset storage.

A preset is a directory:
    <id>/
      meta.json       name, created, engine
      prompt/         engine-specific encoded prompt(s)
      clips/          prompt clips (wav) + transcripts
      profile.json    voice profile (embeddings, prosody stats)
      scores.json     held-out scores + calibration
      adapter/        optional LoRA weights
Deleting a voice means deleting its directory.
"""
