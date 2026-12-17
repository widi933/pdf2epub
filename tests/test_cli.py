from pdf2epub.cli import build_parser


def test_line_height_option_has_default_and_accepts_float():
    parser = build_parser()

    args = parser.parse_args(["input.pdf", "output.epub"])
    assert args.line_height == 1.45

    args = parser.parse_args(["input.pdf", "output.epub", "--line-height", "1.6"])
    assert args.line_height == 1.6
