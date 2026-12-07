import unittest
from pgn_fen_list import fen_list, Board
from pgn_fen_list.core import IllegalMove, parse_movetext

SCHOLAR = """[Event "Scholar's mate"]
[Result "1-0"]

1. e4 e5 2. Bc4 Nc6 3. Qh5 Nf6 4. Qxf7# 1-0
"""


class T(unittest.TestCase):
    def test_start_and_first_move(self):
        f = fen_list("1. e4 *")
        self.assertEqual(f[0], "rnbqkbnr/pppppppp/8/8/8/8/PPPPPPPP/RNBQKBNR w KQkq - 0 1")
        self.assertEqual(f[1], "rnbqkbnr/pppppppp/8/8/4P3/8/PPPP1PPP/RNBQKBNR b KQkq e3 0 1")

    def test_scholars_mate(self):
        f = fen_list(SCHOLAR)
        self.assertEqual(len(f), 8)
        self.assertEqual(f[-1], "r1bqkb1r/pppp1Qpp/2n2n2/4p3/2B1P3/8/PPPP1PPP/RNB1K1NR b KQkq - 0 4")

    def test_castling_updates_rights(self):
        pgn = "1. e4 e5 2. Nf3 Nc6 3. Bc4 Bc5 4. O-O Nf6 *"
        self.assertEqual(
            fen_list(pgn)[-1],
            "r1bqk2r/pppp1ppp/2n2n2/2b1p3/2B1P3/5N2/PPPP1PPP/RNBQ1RK1 w kq - 6 5",
        )

    def test_en_passant_capture(self):
        pgn = "1. e4 a6 2. e5 d5 3. exd6 *"
        self.assertEqual(fen_list(pgn)[-1], "rnbqkbnr/1pp1pppp/p2P4/8/8/8/PPPP1PPP/RNBQKBNR b KQkq - 0 3")

    def test_promotion(self):
        pgn = '[FEN "8/P7/8/8/8/8/k6K/8 w - - 0 1"]\n\n1. a8=Q+ *'
        self.assertEqual(fen_list(pgn)[-1], "Q7/8/8/8/8/8/k6K/8 b - - 0 1")

    def test_disambiguation(self):
        pgn = '[FEN "4k3/8/8/8/8/8/8/R3K2R w - - 0 1"]\n\n1. Rad1 *'
        self.assertEqual(fen_list(pgn)[-1], "4k3/8/8/8/8/8/8/3RK2R b - - 1 1")

    def test_illegal_move_raises(self):
        with self.assertRaises(IllegalMove):
            fen_list("1. e5 *")

    def test_comments_and_variations_ignored(self):
        self.assertEqual(parse_movetext("1. e4 {best} (1. d4 d5) e5 $1 2. Nf3 *"), ["e4", "e5", "Nf3"])


if __name__ == "__main__":
    unittest.main()
