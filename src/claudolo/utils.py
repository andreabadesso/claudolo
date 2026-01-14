"""Utility functions for claudolo."""

import random

# Word lists for random name generation
ADJECTIVES = [
    "brave", "calm", "eager", "fancy", "gentle", "happy", "jolly", "kind",
    "lively", "merry", "nice", "proud", "quick", "sharp", "smart", "swift",
    "bright", "clever", "cosmic", "cyber", "digital", "electric", "frozen",
    "golden", "hidden", "iron", "jade", "lunar", "magic", "neon", "pixel",
    "quantum", "ruby", "silver", "sonic", "stellar", "thunder", "virtual",
]

NOUNS = [
    "penguin", "falcon", "tiger", "dolphin", "phoenix", "dragon", "wolf",
    "panther", "hawk", "fox", "bear", "eagle", "lion", "shark", "cobra",
    "atlas", "cipher", "prism", "nexus", "orbit", "pulse", "spark", "storm",
    "vertex", "zenith", "comet", "nebula", "quasar", "photon", "matrix",
]


def generate_name() -> str:
    """Generate a random instance name like 'brave-penguin-42'."""
    adj = random.choice(ADJECTIVES)
    noun = random.choice(NOUNS)
    num = random.randint(10, 99)
    return f"{adj}-{noun}-{num}"
