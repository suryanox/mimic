"""Probe sentences used to test each candidate prompt.

Varied on purpose: short and long, questions, numbers, emphasis. The list is fixed so every
candidate is compared on identical text.
"""

PROBE_SENTENCES: list[str] = [
    "Good morning.",
    "I'll be there in about twenty minutes.",
    "Could you tell me where the nearest train station is?",
    "The meeting has been moved to Thursday at a quarter to four in the afternoon.",
    "She sells seashells by the seashore, and the shells she sells are surely seashells.",
    "Wait, that can't be right. Let me check again.",
    "Our team shipped three new features, fixed forty-two bugs, and cut load times in half.",
    "It was a quiet evening, and the only sound was the rain tapping softly against the window.",
    "Please remember to bring your passport, your tickets, and a warm jacket.",
    "Honestly, I did not expect it to work the first time!",
    "On the first of March, the company announced a record year, with revenue up eighteen percent.",
    "Thank you so much for your help today.",
]
