#!python
"""glide-brain on PATH: the bundled brain, `glide.cli serve`, with the arguments as typed.

make_launcher.py wraps this in pip's launcher as bin\\glide-brain.exe. It
used to be bin\\glide-brain.cmd, which passed %* through cmd.exe: an
unquoted & | < > or ^ in an argument ran as a command.
"""

import sys

from glide.cli import main

sys.exit(main(["serve", *sys.argv[1:]]))
