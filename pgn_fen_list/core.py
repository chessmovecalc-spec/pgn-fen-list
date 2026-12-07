"""Dependency-free PGN replay. Produces the FEN after each half-move."""
import re
import sys

START_FEN = "rnbqkbnr/pppppppp/8/8/8/8/PPPPPPPP/RNBQKBNR w KQkq - 0 1"
KNIGHT = [(1, 2), (2, 1), (-1, 2), (-2, 1), (1, -2), (2, -1), (-1, -2), (-2, -1)]
KING = [(1, 0), (-1, 0), (0, 1), (0, -1), (1, 1), (1, -1), (-1, 1), (-1, -1)]
ROOK = [(1, 0), (-1, 0), (0, 1), (0, -1)]
BISHOP = [(1, 1), (1, -1), (-1, 1), (-1, -1)]


class IllegalMove(ValueError):
    pass


def sq(name):
    return (ord(name[0]) - 97, int(name[1]) - 1)  # (file, rank), 0-based


def name(f, r):
    return "abcdefgh"[f] + str(r + 1)


class Board:
    def __init__(self, fen=START_FEN):
        parts = fen.split()
        if len(parts) != 6:
            raise ValueError("FEN needs 6 fields")
        self.grid = {}
        for i, row in enumerate(parts[0].split("/")):
            f = 0
            for ch in row:
                if ch.isdigit():
                    f += int(ch)
                else:
                    self.grid[(f, 7 - i)] = ch
                    f += 1
        self.turn = parts[1]
        self.castling = set(parts[2]) - {"-"}
        self.ep = None if parts[3] == "-" else sq(parts[3])
        self.halfmove = int(parts[4])
        self.fullmove = int(parts[5])

    def fen(self):
        rows = []
        for r in range(7, -1, -1):
            row, empty = "", 0
            for f in range(8):
                p = self.grid.get((f, r))
                if p is None:
                    empty += 1
                else:
                    row += (str(empty) if empty else "") + p
                    empty = 0
            rows.append(row + (str(empty) if empty else ""))
        cast = "".join(c for c in "KQkq" if c in self.castling) or "-"
        ep = name(*self.ep) if self.ep else "-"
        return f"{'/'.join(rows)} {self.turn} {cast} {ep} {self.halfmove} {self.fullmove}"

    # --- attack detection -------------------------------------------------
    def attacked(self, target, by_white):
        tf, tr = target
        pawn = "P" if by_white else "p"
        d = -1 if by_white else 1
        for df in (-1, 1):
            if self.grid.get((tf + df, tr + d)) == pawn:
                return True
        n = "N" if by_white else "n"
        if any(self.grid.get((tf + a, tr + b)) == n for a, b in KNIGHT):
            return True
        k = "K" if by_white else "k"
        if any(self.grid.get((tf + a, tr + b)) == k for a, b in KING):
            return True
        for dirs, kinds in ((ROOK, "RQ"), (BISHOP, "BQ")):
            for a, b in dirs:
                f, r = tf + a, tr + b
                while 0 <= f < 8 and 0 <= r < 8:
                    p = self.grid.get((f, r))
                    if p:
                        if p.isupper() == by_white and p.upper() in kinds:
                            return True
                        break
                    f, r = f + a, r + b
        return False

    def in_check(self, white):
        king = "K" if white else "k"
        pos = next(s for s, p in self.grid.items() if p == king)
        return self.attacked(pos, not white)

    # --- move generation --------------------------------------------------
    def pseudo(self):
        """Yield (from, to, promo) for pseudo-legal moves of the side to move."""
        white = self.turn == "w"
        for (f, r), p in list(self.grid.items()):
            if p.isupper() != white:
                continue
            t = p.upper()
            if t == "P":
                d = 1 if white else -1
                start = 1 if white else 6
                last = 7 if white else 0
                if (f, r + d) not in self.grid:
                    targets = [(f, r + d)]
                    if r == start and (f, r + 2 * d) not in self.grid:
                        targets.append((f, r + 2 * d))
                else:
                    targets = []
                for df in (-1, 1):
                    q = (f + df, r + d)
                    o = self.grid.get(q)
                    if (o and o.isupper() != white) or q == self.ep:
                        targets.append(q)
                for q in targets:
                    if q[1] == last:
                        for pr in "QRBN":
                            yield (f, r), q, pr
                    else:
                        yield (f, r), q, None
            elif t in "NK":
                for a, b in (KNIGHT if t == "N" else KING):
                    q = (f + a, r + b)
                    if 0 <= q[0] < 8 and 0 <= q[1] < 8:
                        o = self.grid.get(q)
                        if not o or o.isupper() != white:
                            yield (f, r), q, None
            else:
                dirs = ROOK if t == "R" else BISHOP if t == "B" else ROOK + BISHOP
                for a, b in dirs:
                    q = (f + a, r + b)
                    while 0 <= q[0] < 8 and 0 <= q[1] < 8:
                        o = self.grid.get(q)
                        if o:
                            if o.isupper() != white:
                                yield (f, r), q, None
                            break
                        yield (f, r), q, None
                        q = (q[0] + a, q[1] + b)

    def copy(self):
        b = Board.__new__(Board)
        b.grid = dict(self.grid)
        b.turn, b.castling, b.ep = self.turn, set(self.castling), self.ep
        b.halfmove, b.fullmove = self.halfmove, self.fullmove
        return b

    def apply(self, frm, to, promo=None, castle=None):
        """Apply a move in place. Returns nothing; updates all FEN fields."""
        white = self.turn == "w"
        piece = self.grid.pop(frm)
        was_pawn = piece.upper() == "P"
        captured = self.grid.get(to)
        if piece.upper() == "P" and to == self.ep and frm[0] != to[0]:
            captured = self.grid.pop((to[0], frm[1]))
        if promo:
            piece = promo if white else promo.lower()
        self.grid[to] = piece
        if castle:
            rank = frm[1]
            if castle == "K":
                self.grid[(5, rank)] = self.grid.pop((7, rank))
            else:
                self.grid[(3, rank)] = self.grid.pop((0, rank))
        self.ep = None
        if piece.upper() == "P" and abs(to[1] - frm[1]) == 2:
            self.ep = (frm[0], (frm[1] + to[1]) // 2)
        if piece == "K":
            self.castling -= {"K", "Q"}
        if piece == "k":
            self.castling -= {"k", "q"}
        for s, c in (((0, 0), "Q"), ((7, 0), "K"), ((0, 7), "q"), ((7, 7), "k")):
            if frm == s or to == s:
                self.castling.discard(c)
        self.halfmove = 0 if (was_pawn or captured) else self.halfmove + 1
        if not white:
            self.fullmove += 1
        self.turn = "b" if white else "w"

    def legal(self, frm, to, promo, castle=None):
        b = self.copy()
        b.apply(frm, to, promo, castle)
        return not b.in_check(self.turn == "w")

    def play_san(self, san):
        s = san.rstrip("+#!?")
        white = self.turn == "w"
        rank = 0 if white else 7
        if s in ("O-O", "0-0", "O-O-O", "0-0-0"):
            kind = "K" if s.count("O") + s.count("0") == 2 else "Q"
            right = kind if white else kind.lower()
            king = (4, rank)
            dest = (6, rank) if kind == "K" else (2, rank)
            between = [(5, rank), (6, rank)] if kind == "K" else [(3, rank), (2, rank), (1, rank)]
            ok = (
                right in self.castling
                and all(x not in self.grid for x in between)
                and not self.in_check(white)
                and all(not self.attacked(x, not white) for x in ([(5, rank), (6, rank)] if kind == "K" else [(3, rank), (2, rank)]))
            )
            if not ok:
                raise IllegalMove(san)
            self.apply(king, dest, None, kind)
            return
        m = re.fullmatch(r"([NBRQK])?([a-h])?([1-8])?x?([a-h][1-8])(?:=?([NBRQ]))?", s)
        if not m:
            raise IllegalMove(san)
        piece, ff, fr, dest, promo = m.groups()
        piece = piece or "P"
        to = sq(dest)
        cands = []
        for frm, q, pr in self.pseudo():
            if q != to or self.grid[frm].upper() != piece or pr != promo:
                continue
            if ff and name(*frm)[0] != ff:
                continue
            if fr and name(*frm)[1] != fr:
                continue
            if self.legal(frm, q, pr):
                cands.append((frm, q, pr))
        if len(cands) != 1:
            raise IllegalMove(f"{san} ({'ambiguous' if cands else 'no legal move'})")
        self.apply(*cands[0])


TOKEN = re.compile(r"\{[^}]*\}|;[^\n]*|\([^)]*\)|\$\d+|\d+\.(?:\.\.)?|1-0|0-1|1/2-1/2|\*|[^\s]+")


def parse_movetext(text):
    """Return the list of SAN moves from PGN movetext (comments/variations stripped)."""
    # strip nested variations crudely by repeated removal of innermost parens
    prev = None
    while prev != text:
        prev = text
        text = re.sub(r"\([^()]*\)", " ", text)
    moves = []
    for tok in TOKEN.findall(text):
        if tok[0] in "{;$" or tok in ("1-0", "0-1", "1/2-1/2", "*") or re.fullmatch(r"\d+\.(\.\.)?", tok):
            continue
        moves.append(tok)
    return moves


def split_pgn(text):
    """Yield (headers dict, movetext) for each game in a PGN string."""
    for chunk in re.split(r"\n\s*\n(?=\[)", text.strip()):
        headers = dict(re.findall(r'^\[(\w+)\s+"(.*)"\]\s*$', chunk, re.M))
        body = "\n".join(l for l in chunk.splitlines() if not l.startswith("["))
        if body.strip():
            yield headers, body


def fen_list(pgn_text, include_start=True):
    """Return the FEN list for the first game in pgn_text."""
    headers, body = next(split_pgn(pgn_text))
    board = Board(headers["FEN"]) if "FEN" in headers else Board()
    out = [board.fen()] if include_start else []
    for san in parse_movetext(body):
        board.play_san(san)
        out.append(board.fen())
    return out


def main(argv=None):
    argv = sys.argv[1:] if argv is None else argv
    text = open(argv[0], encoding="utf-8").read() if argv and argv[0] != "-" else sys.stdin.read()
    try:
        for i, fen in enumerate(fen_list(text)):
            print(f"{i}\t{fen}")
    except IllegalMove as e:
        print(f"error: illegal or unreadable move: {e}", file=sys.stderr)
        return 1
    return 0
