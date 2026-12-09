# Math_game

Python Game created as a final study project in Pyladies course Python for Beginners in Ostrava Spring 2020

Hra je napsaná v [pygame](https://pyga.me/) a díky [pygbag](https://pypi.org/project/pygbag/) běží i v prohlížeči.

## Hraní

1. Napiš své jméno a potvrď ho klávesou Enter.
2. Vyber obtížnost (1, 2 nebo 3) a mezerníkem spusť hru.
3. Napiš výsledek padajícího příkladu a potvrď ho Enterem. Čísla jdou psát
   z horní řady i z numerické klávesnice, Backspace maže.
4. Když jsou v jednom kbelíku 3 příklady a spadne do něj další, hra končí.

Nejlepší skóre se ukládá v prohlížeči (na počítači do souboru `data_in_json.txt`).

## Spuštění na počítači

```
pip install pygame-ce
python main.py
```

## Spuštění v prohlížeči na počítači

```
pip install pygbag
python -m pygbag .
```

Pak otevři http://localhost:8000.

## Zveřejnění na GitHub Pages

Na GitHubu otevři **Settings → Pages** a v části *Build and deployment* nastav
**Source: GitHub Actions**. Potom se hra po každém nahrání do větve `main`
sama sestaví a zveřejní na adrese `https://<uživatel>.github.io/Math_game/`.
