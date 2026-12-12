import os
import sys

if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "test":
        os.environ.setdefault("DJANGO_SETTINGS_MODULE", "settings.env.test")
    from settings.bootstrap import configure

    configure()
    from django.core.management import execute_from_command_line

    execute_from_command_line(sys.argv)
