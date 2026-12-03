import string
from dataclasses import dataclass
import re



TOKEN_SPEC = [
    ('COMMENT', r'#[^\n]*'),
    ('NUM',     r'[0-9]+(?:\.[0-9]+)?'),
    ('ID',      r'[A-Za-z_][A-Za-z0-9_]*'),
    ('PLUS',    r'\+'),
    ('MINUS',   r'-'),
    ('STAR',    r'\*'),
    ('SLASH',   r'/'),
    ('ASSIGN',  r'='),
    ('LPAREN',  r'\('),
    ('RPAREN',  r'\)'),
    ('NEWLINE', r'\n'),
    ('SKIP',    r'[ \t\r]+'),
    ('ERROR',   r'.'),
]

MASTER = re.compile('|'.join(f'(?P<{nom}>{motif})' for nom, motif in TOKEN_SPEC))

DIGITS = '0123456789'
letters = string.ascii_letters + '_'
KEYWORDS = {'let', 'print'}
SINGLE = {
    '+' : 'PLUS',
    '-' : 'MINUS', 
    '*' : 'STAR',
    '/' : 'SLASH', 
    '=' : 'ASSIGN',
    '(' : 'LPAREN',
    ')' : 'RPAREN'
}

@dataclass
class Token :
    kind : str
    text : str
    line : int = 1
    col : int = 1
    attr : object = None
    
class LexError(Exception) :
    pass

def kinds(tokens) :
    return [t.kind for t in tokens]

# etape 2)
def lex(src) :
    """ cette fonction prend un texte en entree et retourne la liste des tokens
    de tous les elements dans ce texte """
    
    # tokens : represente la liste des tokens a renvoyer
    # i : represente l'indice de l'element a analyser
    # line : represente le numero de ligne 
    # col : represente le numero de colonne
    tokens = []
    i, line, col = 0, 1, 1
    
    
    # Etape de parcour et reconnaissance des mots
    while i < len(src) :
        c = src[i]
    
        # 1) Aller a la ligne si, retour a la ligne
        if (c == '\n') :
            i += 1
            col = 1
            line += 1
            
        # 2) Ignorer les espaces
        elif (c.isspace()) :
            i += 1
            col += 1
        
        # 3) ignorer les commentaires 
        elif (c == '#') :
            # tant qu'on a pas atteint la fin de la chaine et que nous sommes sur le commentaire (c != '\n')
            while (i < len(src) and src[i] != '\n') :
                i += 1
                col += 1
            
                
        # 4) Extraction des nombres (entiers et decimaux)
        elif (c in DIGITS) :
            start, start_col = i, col
            # Tant qu'on lit le nombre
            while i < len(src) and src[i] in DIGITS :
                i += 1
                col += 1
                
            if i + 1 < len(src) and src[i] == '.'  and src[i + 1] in DIGITS :
                i += 1
                col += 1
                while (i < len(src) and src[i] in DIGITS) :
                    i += 1
                    col += 1
            tokens.append(Token('NUM', src[start:i], line, start_col ))
  
        # 5)  Extraction des chaines de caracteres('ID', 'KEYWORDS')
        elif (c in letters) :
            start, start_col = i, col
            while(i < len(src) and src[i] in letters + DIGITS) :
                i += 1
                col += 1
            word = src[start:i]
            kind = word.upper() if word in KEYWORDS else 'ID'
            tokens.append(Token(kind, word, line, start_col))
            
        # 6) operateurs et parentheses 
        elif c in SINGLE.keys() :
            tokens.append(Token(SINGLE[c], c, line, col))
            i += 1
            col += 1
            
        # 7) Tout le reste : erreur lexical avec position
        else :
            raise LexError(f"Caractere illegal {c!r} (ligne {ligne}, colonne {col})")
                
        
    return tokens


# etape 7)
# Lexeur avec le module re
def lexer(src) :
    """Implementation du lexer en utilisant les expressions regulieres"""
    tokens, i = [], 0
    line, line_start = 1, 0           # line_start = index du 1er caractère de la ligne
    while i < len(src):
        m = MASTER.match(src, i)      # reconnaissance exactement en i
        kind, text = m.lastgroup, m.group()
        col = i - line_start + 1      # colonne (1-based)

        if kind == 'NEWLINE':
            line += 1
            line_start = m.end()
        elif kind in ('SKIP', 'COMMENT'):
            pass                      # ignorés : aucun jeton
        elif kind == 'ERROR':
            raise LexError(f"caractere illegal {text!r} (ligne {line}, colonne {col})")
        else:
            if kind == 'ID' and text in KEYWORDS:
                kind = text.upper()   # 'let' -> 'LET'
            tokens.append(Token(kind, text, line, col))

        i = m.end()                   # le doigt avance de la longueur du lexème
    return tokens

def iter_tokens(src, with_eof=False):
    """Fonction qui me recupere mes expressions regulieres et extrait mes tokens"""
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
            raise LexError(f"caractere illegal {text!r} (ligne {line}, colonne {col})")
        else:
            if kind == 'ID' and text in KEYWORDS:
                kind = text.upper()
            yield Token(kind, text, line, col)      # yield au lieu de append
        i = m.end()
    if with_eof:
        yield Token('EOF', '', line, len(src) - line_start + 1)

def lex(src):                   # les assert des étapes 2 à 7 restent valables
    return list(iter_tokens(src))

class SymbolTable:
    """Pour ma table de symbole"""
    def __init__(self):
        self.index = {}

    def intern(self, name):
        return self.index.setdefault(name, len(self.index))
    
class TokenStream:
    def __init__(self, src, symbols):
        self._gen = iter_tokens(src, with_eof=True)
        self._symbols = symbols
        self._buffer = None        # jeton lu d'avance par peek()
        self._eof = None           # mémorise EOF une fois atteint

    def _fetch(self):
        if self._eof is not None:
            return self._eof
        tok = next(self._gen)
        if tok.kind == 'ID':
            tok.attr = self._symbols.intern(tok.text)
        elif tok.kind == 'EOF':
            self._eof = tok
        return tok

    def peek(self):
        if self._buffer is None:
            self._buffer = self._fetch()
        return self._buffer

    def next(self):
        tok = self.peek()
        self._buffer = None
        return tok
   
   

def somme(ts):
    total = float(ts.next().text)
    while ts.peek().kind == 'PLUS':
        ts.next()
    total += float(ts.next().text)
    return total

if __name__ == "__main__" :
    # etape 1)
    lexeme1 = Token('NUM', '42')
    print(lexeme1.kind, lexeme1.text, lexeme1.line, lexeme1.col, lexeme1.attr)
    print(letters)
    mot = """
    let x = 3.5 + (2 + y) # calcul
    print x
    """
    chaine = mot.split('\n')
    print(chaine, " ".isspace())
    print(string.digits)
    print("---"*20)
    
    #etape 2-4) 
    assert kinds(lex('12 7 305')) == ['NUM', 'NUM', 'NUM']
    assert [t.text for t in lex('12 7 305')] == ['12', '7', '305']
    assert kinds(lex("let x")) == ["LET", "ID"]
    assert kinds(lex('letter')) == ['ID']
    assert kinds(lex("x1 _tmp")) == ['ID', 'ID']
    assert kinds(lex('(a+b)*2')) == ['LPAREN', 'ID', 'PLUS', 'ID', 'RPAREN', 'STAR', 'NUM']
    
    # etape 5
    assert [t.text for t in lex('3.14 + 2')] == ['3.14', '+', '2']
    assert kinds(lex('7 # note\n8')) == ['NUM', 'NUM']
    
    # Etape 6
    t = lex('let x\n y')
    print(t)
    # assert (t[2].line, t[2].col) == (2, 3) # va lever une exception
    
    # try:
    #     lex('3 $ 4')
    #     assert False
    # except LexError as e:
    #     assert 'ligne 1, colonne 3' in str(e)
    # try:
    #     lex('3.')
    #     assert False
    # except LexError:
    #     pass
    
    # etape 8)
    # assert somme(TokenStream('1 + 2 + 3.5', SymbolTable())) == 6.5
    ts = TokenStream('x = x + y', SymbolTable())
    toks = [ts.next() for _ in range(5)]
    assert [t.attr for t in toks if t.kind == 'ID'] == [0, 0, 1]
    assert ts.next().kind == 'EOF'
    
    
    
    
    
    
    
    
    
    