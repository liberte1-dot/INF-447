# =============================================================================
# INF447 - TP1 : Analyse lexicale (lexer / scanner) pour le langage MiniCalc
# =============================================================================
#
# RAPPEL DU ROLE D'UN LEXER
# -------------------------
# Le lexer lit le texte source caractere par caractere et le transforme en une
# liste (ou un flot) de JETONS (tokens). Il :
#   - regroupe les caracteres en unites (nombre, identificateur, operateur...) ;
#   - elimine ce qui est inutile (espaces, retours a la ligne, commentaires) ;
#   - signale les erreurs lexicales (caractere illegal) avec leur position.
#
# VOCABULAIRE (exercice A1)
# -------------------------
#   - LEXEME : la suite exacte de caracteres lue dans le texte   -> "3.5"
#   - JETON  : la categorie (+ le lexeme + la position)          -> NUM
#   - MOTIF  : la regle (expression reguliere) qui decrit le jeton -> [0-9]+(\.[0-9]+)?
#
# Exemple pour la ligne :  let x = 3.5 * (2 + y) # calcul
#   lexeme | jeton  | motif
#   -------+--------+------------------------------
#   let    | LET    | mot cle reserve "let"
#   x      | ID     | [A-Za-z_][A-Za-z0-9_]*
#   =      | ASSIGN | =
#   3.5    | NUM    | [0-9]+(\.[0-9]+)?
#   *      | STAR   | \*
#   (      | LPAREN | \(
#   2      | NUM    | ...
#   +      | PLUS   | \+
#   y      | ID     | ...
#   )      | RPAREN | \)
# Ne produisent AUCUN jeton : les espaces et le commentaire "# calcul".
#
# PSEUDO-CODE DE LA BOUCLE PRINCIPALE (exercice C2)
# -------------------------------------------------
#   i <- 0 ; ligne <- 1 ; colonne <- 1
#   tant que i < longueur(texte) :
#       c <- texte[i]
#       si c est un retour a la ligne : ligne++, colonne <- 1, i++
#       sinon si c est un espace      : on avance (aucun jeton)
#       sinon si c == '#'             : on saute jusqu'a la fin de ligne
#       sinon si c est un chiffre     : lire le plus long nombre -> jeton NUM
#       sinon si c est une lettre/_   : lire le plus long mot -> ID ou mot cle
#       sinon si c est un operateur   : jeton correspondant, on avance de 1
#       sinon                         : ERREUR lexicale (caractere, ligne, colonne)
#   renvoyer la liste des jetons
# =============================================================================

# -----------------------------------------------------------------------------
# IMPORTS
# -----------------------------------------------------------------------------
import re                           # module des expressions regulieres (etape 7)
import string                       # fournit string.ascii_letters (a-z et A-Z)
from dataclasses import dataclass   # decorateur qui genere __init__, __repr__...


# -----------------------------------------------------------------------------
# GABARIT COMMUN : constantes du TP (donnees par l'enonce)
# -----------------------------------------------------------------------------

# Chiffres : sert a tester "ce caractere est-il un chiffre ?" avec "c in DIGITS".
DIGITS = '0123456789'

# Lettres autorisees pour commencer un identificateur : a-z, A-Z et le tiret bas.
# (Dans l'enonce la constante s'appelle LETTERS, en majuscules.)
LETTERS = string.ascii_letters + '_'

# Mots cles reserves de MiniCalc. Un ensemble (set) rend le test "mot in KEYWORDS"
# tres rapide. "let" est un mot cle, mais "letter" est un identificateur.
KEYWORDS = {'let', 'print'}

# Operateurs et parentheses d'UN SEUL caractere : on associe le caractere
# a la categorie de jeton correspondante.
SINGLE = {
    '+': 'PLUS',
    '-': 'MINUS',
    '*': 'STAR',
    '/': 'SLASH',
    '=': 'ASSIGN',
    '(': 'LPAREN',
    ')': 'RPAREN',
}


# -----------------------------------------------------------------------------
# ETAPE 1 : LE JETON
# -----------------------------------------------------------------------------
# Un jeton = une categorie + un lexeme + une position (+ un attribut optionnel).
# @dataclass cree automatiquement le constructeur Token(kind, text, line, col, attr)
# et un affichage lisible. Les champs avec "= valeur" sont facultatifs.
@dataclass
class Token:
    kind: str            # categorie du jeton : 'NUM', 'ID', 'LET', 'PLUS', 'EOF'...
    text: str            # lexeme : le texte exact lu dans la source
    line: int = 1        # numero de ligne (la premiere ligne vaut 1)
    col: int = 1         # numero de colonne (la premiere colonne vaut 1)
    attr: object = None  # attribut libre (ex. numero dans la table des symboles)


# Exception propre au lexer : permet de distinguer une erreur lexicale
# d'une autre erreur Python (NameError, ValueError...).
class LexError(Exception):
    pass


# Fonction utilitaire pour les tests : ne garde que les categories des jetons.
# kinds(lex('let x')) renvoie ['LET', 'ID'].
def kinds(tokens):
    return [t.kind for t in tokens]


# -----------------------------------------------------------------------------
# ETAPES 2 a 6 : LEXER ECRIT "A LA MAIN"
# -----------------------------------------------------------------------------
# Une seule fonction, construite progressivement :
#   etape 2 : entiers separes par des espaces
#   etape 3 : identificateurs et mots cles
#   etape 4 : operateurs et parentheses
#   etape 5 : decimaux et commentaires
#   etape 6 : positions (ligne, colonne) et erreurs lexicales
def lex_manuel(src):
    """Prend un texte et renvoie la liste de ses jetons (version manuelle)."""

    tokens = []                 # liste des jetons a renvoyer
    i = 0                       # indice du caractere en cours d'analyse
    line, col = 1, 1            # position courante (ligne 1, colonne 1 au depart)

    # Boucle principale : on avance dans src jusqu'a la fin du texte.
    while i < len(src):
        c = src[i]              # caractere courant

        # --- Retour a la ligne -------------------------------------------------
        # On passe a la ligne suivante et la colonne repart a 1.
        # Ce test est place AVANT celui des espaces, car '\n'.isspace() est vrai.
        if c == '\n':
            i += 1
            col = 1
            line += 1

        # --- Espaces, tabulations, '\r' (etape 2) ------------------------------
        # Ils n'ont aucun jeton : on avance simplement d'un caractere.
        elif c.isspace():
            i += 1
            col += 1

        # --- Commentaires (etape 5) --------------------------------------------
        # Un commentaire va de '#' jusqu'a la fin de la ligne (sans consommer '\n',
        # qui sera traite au tour suivant pour mettre a jour ligne et colonne).
        elif c == '#':
            while i < len(src) and src[i] != '\n':
                i += 1
                col += 1

        # --- Nombres entiers et decimaux (etapes 2 et 5) -----------------------
        elif c in DIGITS:
            start, start_col = i, col       # on memorise ou le nombre commence

            # Partie entiere : on lit tous les chiffres consecutifs
            # (regle du plus long lexeme).
            while i < len(src) and src[i] in DIGITS:
                i += 1
                col += 1

            # Partie decimale : un point n'appartient au nombre QUE s'il est
            # suivi d'au moins un chiffre. Ainsi "3." n'est pas un nombre :
            # on s'arrete apres "3" et le '.' provoquera une erreur lexicale.
            if i + 1 < len(src) and src[i] == '.' and src[i + 1] in DIGITS:
                i += 1                      # on consomme le point
                col += 1
                while i < len(src) and src[i] in DIGITS:
                    i += 1
                    col += 1

            # src[start:i] est le lexeme complet. On cree le jeton avec la
            # colonne de DEBUT du nombre (start_col), pas la colonne actuelle.
            tokens.append(Token('NUM', src[start:i], line, start_col))

        # --- Identificateurs et mots cles (etape 3) ----------------------------
        elif c in LETTERS:
            start, start_col = i, col
            # Un identificateur : une lettre ou '_', puis lettres, chiffres ou '_'.
            # On lit le PLUS LONG mot possible : c'est ce qui distingue
            # "letter" (un seul ID) de "let" (mot cle).
            while i < len(src) and src[i] in LETTERS + DIGITS:
                i += 1
                col += 1
            word = src[start:i]
            # Si le mot est reserve, la categorie devient 'LET' ou 'PRINT',
            # sinon c'est un simple 'ID'.
            kind = word.upper() if word in KEYWORDS else 'ID'
            tokens.append(Token(kind, word, line, start_col))

        # --- Operateurs et parentheses (etape 4) -------------------------------
        elif c in SINGLE:
            tokens.append(Token(SINGLE[c], c, line, col))
            i += 1
            col += 1

        # --- Tout le reste : erreur lexicale (etape 6) -------------------------
        # Le message contient la position pour aider l'utilisateur.
        else:
            raise LexError(f"caractère illégal {c!r} (ligne {line}, colonne {col})")

    return tokens


# -----------------------------------------------------------------------------
# ETAPE 7 : LEXER AVEC LE MODULE re (EXPRESSIONS REGULIERES)
# -----------------------------------------------------------------------------
# On decrit chaque jeton par une expression reguliere, puis on les combine
# en UNE SEULE expression "maitre" avec des groupes nommes (?P<nom>...).
#
# ATTENTION : l'ORDRE COMPTE. Python essaie les alternatives de gauche a droite
# et prend la PREMIERE qui convient (pas la plus longue). Exemples :
#   - NUM avant ERROR, sinon '.' (ERROR) avaleraient les chiffres ;
#   - ERROR toujours EN DERNIER : il accepte n'importe quel caractere.
TOKEN_SPEC = [
    ('COMMENT', r'#[^\n]*'),             # '#' puis tout sauf fin de ligne
    ('NUM',     r'[0-9]+(?:\.[0-9]+)?'), # entier, ou decimal avec >= 1 chiffre apres le point
    ('ID',      r'[A-Za-z_][A-Za-z0-9_]*'),  # lettre/_ puis lettres, chiffres, _
    ('PLUS',    r'\+'),                  # les symboles speciaux sont "echappes" par \
    ('MINUS',   r'-'),
    ('STAR',    r'\*'),
    ('SLASH',   r'/'),
    ('ASSIGN',  r'='),
    ('LPAREN',  r'\('),
    ('RPAREN',  r'\)'),
    ('NEWLINE', r'\n'),                  # fin de ligne : sert a compter les lignes
    ('SKIP',    r'[ \t\r]+'),            # espaces, tabulations (ignores)
    ('ERROR',   r'.'),                   # n'importe quel autre caractere = erreur
]

# On assemble : (?P<COMMENT>...)|(?P<NUM>...)|... puis on compile une fois pour toutes.
# '|'.join(...) colle les morceaux avec le symbole "ou".
MASTER = re.compile('|'.join(f'(?P<{nom}>{motif})' for nom, motif in TOKEN_SPEC))


def lex_re(src):
    """Meme travail que lex_manuel, mais avec l'expression reguliere maitre."""
    tokens = []
    i = 0                      # position du "doigt" dans le texte
    line = 1                   # numero de ligne courant
    line_start = 0             # indice du premier caractere de la ligne courante

    while i < len(src):
        # match(src, i) cherche une correspondance EXACTEMENT a la position i.
        # Comme ERROR accepte tout caractere, m n'est jamais None (sauf '\n'
        # deja couvert par NEWLINE, donc pas de souci).
        m = MASTER.match(src, i)
        kind = m.lastgroup     # nom du groupe qui a reconnu le lexeme
        text = m.group()       # le lexeme reconnu
        col = i - line_start + 1   # colonne (1-based) = distance depuis le debut de ligne

        if kind == 'NEWLINE':
            line += 1                  # nouvelle ligne
            line_start = m.end()       # elle commence juste apres le '\n'
        elif kind in ('SKIP', 'COMMENT'):
            pass                       # ignores : aucun jeton
        elif kind == 'ERROR':
            raise LexError(f"caractère illégal {text!r} (ligne {line}, colonne {col})")
        else:
            # Un mot reconnu comme ID peut en fait etre un mot cle.
            if kind == 'ID' and text in KEYWORDS:
                kind = text.upper()    # 'let' -> 'LET'
            tokens.append(Token(kind, text, line, col))

        i = m.end()            # on avance de la longueur du lexeme reconnu

    return tokens


# -----------------------------------------------------------------------------
# ETAPE 8 : INTERFACE AVEC L'ANALYSEUR SYNTAXIQUE (producteur / consommateur)
# -----------------------------------------------------------------------------

# 8a) Le lexer devient un GENERATEUR : au lieu de construire toute la liste,
# il produit les jetons UN PAR UN avec "yield", a la demande du consommateur.
# with_eof=True ajoute un jeton special 'EOF' (End Of File) en fin de flux.
def iter_tokens(src, with_eof=False):
    i, line, line_start = 0, 1, 0
    while i < len(src):
        m = MASTER.match(src, i)
        kind, text = m.lastgroup, m.group()
        col = i - line_start + 1
        if kind == 'NEWLINE':
            line += 1
            line_start = m.end()
        elif kind in ('SKIP', 'COMMENT'):
            pass
        elif kind == 'ERROR':
            raise LexError(f"caractère illégal {text!r} (ligne {line}, colonne {col})")
        else:
            if kind == 'ID' and text in KEYWORDS:
                kind = text.upper()
            yield Token(kind, text, line, col)   # yield : on "livre" le jeton et on se met en pause
        i = m.end()
    if with_eof:
        # Le jeton EOF a pour colonne la position juste apres le dernier caractere.
        yield Token('EOF', '', line, len(src) - line_start + 1)


# 8b) lex version finale : renvoie une liste a partir du generateur.
# C'est cette version que les assert des etapes 2 a 7 utilisent.
def lex(src):
    return list(iter_tokens(src))


# 8c) Table des symboles : donne un numero unique a chaque nom de variable.
# Le premier nom rencontre recoit 0, le suivant 1, etc. Un meme nom
# retrouve toujours le meme numero.
class SymbolTable:
    def __init__(self):
        self.index = {}                  # dictionnaire : nom -> numero

    def intern(self, name):
        # setdefault(cle, valeur) : renvoie le numero deja present si le nom existe,
        # sinon l'enregistre avec len(self.index) (= prochain numero libre).
        return self.index.setdefault(name, len(self.index))


# 8d) TokenStream : un flot de jetons avec "regard en avant" (lookahead).
# Un analyseur syntaxique a besoin de :
#   peek() : voir le prochain jeton SANS le consommer ;
#   next() : le consommer.
class TokenStream:
    def __init__(self, src, symbols):
        self._gen = iter_tokens(src, with_eof=True)  # generateur de jetons (avec EOF)
        self._symbols = symbols                      # table des symboles partagee
        self._buffer = None                          # jeton lu d'avance par peek()
        self._eof = None                             # on memorise EOF une fois atteint

    def _fetch(self):
        """Va chercher un nouveau jeton dans le generateur."""
        # Si EOF a deja ete atteint, on le renvoie toujours : un generateur
        # epuise leverait StopIteration si on rappelait next(self._gen).
        if self._eof is not None:
            return self._eof
        tok = next(self._gen)                        # jeton suivant du generateur
        if tok.kind == 'ID':
            # Les identificateurs recoivent un attribut numerique (via la table).
            tok.attr = self._symbols.intern(tok.text)
        elif tok.kind == 'EOF':
            self._eof = tok                          # on retient EOF
        return tok

    def peek(self):
        """Renvoie le prochain jeton sans l'avancer."""
        if self._buffer is None:                     # rien en reserve : on lit
            self._buffer = self._fetch()
        return self._buffer                          # appels repetes : meme jeton

    def next(self):
        """Renvoie le prochain jeton et avance dans le flux."""
        tok = self.peek()                            # on s'assure qu'il est lu
        self._buffer = None                          # le buffer est vide : on a consomme
        return tok


# Mini "analyseur syntaxique" fourni par l'enonce : calcule  nombre (+ nombre)*
# Sert uniquement a verifier que TokenStream fonctionne.
def somme(ts):
    total = float(ts.next().text)                    # premier nombre
    while ts.peek().kind == 'PLUS':                  # tant que le prochain jeton est '+'
        ts.next()                                    # on consomme le '+'
        total += float(ts.next().text)               # on ajoute le nombre suivant
        # (CORRECTION : cette ligne doit etre DANS la boucle, sinon on n'ajoute
        #  qu'une seule fois, apres la fin du while.)
    return total


# -----------------------------------------------------------------------------
# TESTS : un test (assert) echoue en levant AssertionError s'il est faux.
# Si le programme se termine sans erreur, tout est correct.
# -----------------------------------------------------------------------------
def tester(lexeur):
    """Rejoue tous les tests des etapes 2 a 6 sur la fonction de lexer donnee."""

    # Etape 2 : entiers
    assert kinds(lexeur('12 7 305')) == ['NUM', 'NUM', 'NUM']
    assert [t.text for t in lexeur('12 7 305')] == ['12', '7', '305']

    # Etape 3 : identificateurs et mots cles ('letter' reste un ID)
    assert kinds(lexeur('let x')) == ['LET', 'ID']
    assert kinds(lexeur('letter')) == ['ID']
    assert kinds(lexeur('x1 _tmp')) == ['ID', 'ID']

    # Etape 4 : operateurs et parentheses
    assert kinds(lexeur('(a+b)*2')) == ['LPAREN', 'ID', 'PLUS', 'ID', 'RPAREN', 'STAR', 'NUM']

    # Etape 5 : decimaux et commentaires
    assert [t.text for t in lexeur('3.14 + 2')] == ['3.14', '+', '2']
    assert kinds(lexeur('7 # note\n8')) == ['NUM', 'NUM']

    # Etape 6 : positions.
    # NOTE : l'enonce ecrit 'let x\n y' (UN espace) avec (2, 3) attendu : c'est une
    # faute. Avec un seul espace, 'y' est en colonne 2. Il faut DEUX espaces.
    t = lexeur('let x\n  y')
    assert (t[2].line, t[2].col) == (2, 3)
    t = lexeur('let x\n y')                  # version a un espace -> colonne 2
    assert (t[2].line, t[2].col) == (2, 2)

    # Etape 6 : erreurs lexicales avec position
    try:
        lexeur('3 $ 4')
        assert False, "une LexError etait attendue"
    except LexError as e:
        assert 'ligne 1, colonne 3' in str(e)   # '$' est le 3e caractere
    try:
        lexeur('3.')                            # '3' est un NUM, '.' est illegal
        assert False, "une LexError etait attendue"
    except LexError:
        pass


if __name__ == "__main__":
    # Etape 1 : creer un jeton a la main et verifier ses champs
    lexeme1 = Token('NUM', '42')
    assert (lexeme1.kind, lexeme1.text, lexeme1.line, lexeme1.col, lexeme1.attr) == \
           ('NUM', '42', 1, 1, None)
    print("Etape 1 OK :", lexeme1)

    # Exemple fil rouge de l'enonce : jetons attendus pour la premiere ligne
    programme = """
let x = 3.5 * (2 + y) # calcul
print x
"""
    print(kinds(lex(programme)))
    # Premiere ligne : LET ID ASSIGN NUM STAR LPAREN NUM PLUS ID RPAREN, puis PRINT ID

    # Etapes 2 a 6 : on teste la version manuelle ET la version regex
    tester(lex_manuel)
    print("Etapes 2 a 6 OK (version manuelle)")
    tester(lex_re)
    print("Etape 7 OK (version expressions regulieres)")
    tester(lex)
    print("lex (generateur) OK")

    # Etape 8 : TokenStream, table des symboles et somme
    assert somme(TokenStream('1 + 2 + 3.5', SymbolTable())) == 6.5
    ts = TokenStream('x = x + y', SymbolTable())
    toks = [ts.next() for _ in range(5)]           # x = x + y -> 5 jetons
    # x -> 0, x -> 0 (meme variable, meme numero), y -> 1
    assert [t.attr for t in toks if t.kind == 'ID'] == [0, 0, 1]
    assert ts.next().kind == 'EOF'                 # puis le jeton de fin de flux
    assert ts.next().kind == 'EOF'                 # EOF reste renvoye indefiniment
    print("Etape 8 OK (TokenStream, SymbolTable, somme)")

    print("\nTous les tests passent.")
