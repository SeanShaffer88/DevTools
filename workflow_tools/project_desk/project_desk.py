"""Run the DevTools Project Desk commands without installing packages."""

import argparse

import collect_github
import ctxdrop_recipe
import project_resume
import release_bin
import release_desk
import release_receipt
import windows_proof


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    collect_github.register(commands)
    ctxdrop_recipe.register(commands)
    release_desk.register(commands)
    windows_proof.register(commands)
    release_receipt.register(commands)
    project_resume.register(commands)
    release_bin.register(commands)
    args = parser.parse_args(argv)
    return args.handler(args)


if __name__ == "__main__":
    raise SystemExit(main())
