# pgn-fen-list

Replay a PGN game and print the FEN after every half-move. Pure Python standard library, no dependencies, one file of logic (`pgn_fen_list/core.py`).

Handy when you want to step through a game position by position, feed each position to an engine, or build a training set of positions from your own games.

I built [ChessMoveCalc](https://chessmovecalc.com/blog/chess-position-analysis-for-beginners/), a free browser tool that analyses a position from its FEN, and this script is a small standalone companion for working with FENs. It does not depend on the site.

## Usage

```bash
python3 -m pgn_fen_list examples/scholars-mate.pgn
# or read from stdin
cat game.pgn | python3 -m pgn_fen_list -
```

Output is `ply<TAB>FEN`, where ply 0 is the starting position:

```text
0	rnbqkbnr/pppppppp/8/8/8/8/PPPPPPPP/RNBQKBNR w KQkq - 0 1
1	rnbqkbnr/pppppppp/8/8/4P3/8/PPPP1PPP/RNBQKBNR b KQkq e3 0 1
2	rnbqkbnr/pppp1ppp/8/4p3/4P3/8/PPPP1PPP/RNBQKBNR w KQkq e6 0 2
3	rnbqkbnr/pppp1ppp/8/4p3/2B1P3/8/PPPP1PPP/RNBQK1NR b KQkq - 1 2
4	r1bqkbnr/pppp1ppp/2n5/4p3/2B1P3/8/PPPP1PPP/RNBQK1NR w KQkq - 2 3
5	r1bqkbnr/pppp1ppp/2n5/4p2Q/2B1P3/8/PPPP1PPP/RNB1K1NR b KQkq - 3 3
6	r1bqkb1r/pppp1ppp/2n2n2/4p2Q/2B1P3/8/PPPP1PPP/RNB1K1NR w KQkq - 4 4
7	r1bqkb1r/pppp1Qpp/2n2n2/4p3/2B1P3/8/PPPP1PPP/RNB1K1NR b KQkq - 0 4
```

As a library:

```python
from pgn_fen_list import fen_list

fens = fen_list(open("game.pgn").read())
print(fens[-1])
```

## What it handles

- Castling (with rights tracking and the "not through check" rule), en passant, promotion, disambiguation (`Rad1`, `N5d7`)
- Comments `{...}`, `;` comments, NAGs (`$1`), nested variations (ignored), result tokens
- A `[FEN "..."]` header for games that start from a custom position
- The en passant square is written after every double pawn push (the same convention as Lichess and python-chess), not only when a capture is possible

Only the first game of a multi-game file is read. An illegal or unreadable move stops with a clear error and exit code 1.

## Tests

```bash
python3 -m unittest discover -s tests -t .
```

The unit tests cover Scholar's mate, castling rights, en passant, promotion and disambiguation. I also cross-checked the replay against python-chess on 300 random legal games (about 43,000 half-moves) and every FEN matched.

## License

MIT, see [LICENSE](LICENSE).
