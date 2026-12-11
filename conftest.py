# Keep a plain pytest run from writing bytecode (B-119).
import sys

sys.dont_write_bytecode = True
