import string
from dataclasses import dataclass
import re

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

def lex(src) :
    """ cette fonction prend un texte en entree et retourne la liste des tokens
    de tous les elements dans ce texte """
    
    # tokens : represente la liste des tokens a renvoyer
    # i : represente l'indice de l'element a analyser
    # line : represente le numero de ligne 
    # col : represente le numero de colonne
    tokens = []
    i, line, col = 0, 1, 1
    
    
    # Etape de parcour etreconnaissance des mots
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
            while (i < len(src) and c != '\n') :
                i += 1
                col += 1
                c = src[i]
                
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


# Lexeur avec le module re
def lexer(src) :
    """Implementation du """



if __name__ == "__main__" :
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
    
    # 2) 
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
    
    