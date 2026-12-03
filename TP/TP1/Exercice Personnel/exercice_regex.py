import re

s = 'Commande 4521 du 12/03'
print(re.search(r"\d+", s))
print(re.findall(r'\d+', s))
print(re.match(r'\w+', s))