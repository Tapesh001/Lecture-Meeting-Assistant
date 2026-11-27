import sys

from app.ai.client import AIError
from app.ai.llm import generate_fast_reply
from app.config import Settings


def main() -> int:
    try:
        reply = generate_fast_reply("Greet a LectureLens student in one short sentence.", Settings())
    except AIError as exc:
        print(exc, file=sys.stderr)
        return 1
    except Exception:
        # SDK and transport exceptions can include private request details.
        print("Could not reach Gemini. Check your network and local settings.", file=sys.stderr)
        return 1
    print(reply)
    return 0


if __name__ == "__main__":
    sys.exit(main())
