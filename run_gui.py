import sys

if getattr(sys, "frozen", False):
    from leTruc.web.unblock import unblock_bundled_files
    unblock_bundled_files()  # avant tout import de pywebview/pythonnet

from leTruc.web.app import main

if __name__ == '__main__':
    sys.exit(main())
