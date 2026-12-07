# ============================================================
#  LOGGER  (a record of what went wrong, and when)
#
#  When the bot runs on its own (for example from Windows Task
#  Scheduler) nobody is watching the screen. So every error is
#  also written, with the date and time, to momentum/bot_log.txt.
# ============================================================

import datetime

# ---------- SETTINGS ----------
LOG_FILE = "momentum/bot_log.txt"    # run from the main trading-bot folder, so this path points to the right place
# ------------------------------


# Prints the message and adds it, with today's date and time, as a new line at the end of momentum/bot_log.txt.
def log(message):
    print(message)

    now_text = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")     # for example "2026-12-07 21:14:03"

    # "a" means append: add to the end of the file and keep what is already there.
    # ("w" would wipe the file every time.) If the file does not exist yet, "a" creates it.
    with open(LOG_FILE, "a", encoding="utf-8") as file:
        file.write(now_text + "  " + message + "\n")
