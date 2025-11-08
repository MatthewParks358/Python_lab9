import json
import os
import re
import sys

true = True
false = False

HOW_MANY_BOOK = 1
LINE = 128
PAGE = 64
pages = {}
page_number=0
line_window = {}
line_number = 0
char_window = []
seed = 1

# I went down a PRNG rabbit hole immediately after posting to the discussion forum and found this PRNG that seems to work pretty well.
# I tried creating my own PRNGs by combining multiple different types of other PRNGs, which I heard was an effective way to get a better PRNG,
# but this one in particular doesn't seem to mesh well with any other PRNGs that I combined it with, so it's a standalone thing for now.
def newlib_prng():
    global seed
    seed = ((6364136223846793005 * seed + 1) % 0x7FFFFFFFFFFFFFFF) & 0x7FFFFFFF00000000 >> 32
    return seed

# I also wrote a function to automatically find the constants that produced the highest period xorshift PRNG, and it came up with this:
# It has a period of 131070, which I don't think is enough for an application like encryption, so I don't use it here.
def prng_xorshift():
    global seed
    seed = ((seed << 1) ^ (seed >> 5) ^ (seed << 6)) % 2**32
    return seed

def clean_line(line):
    return line.strip().replace( '-', '' ) + ' '

def process_char(char):
    global char_window
    char_window.append(char)
    if len(char_window) == LINE:
        add_line()

def process_page(line, line_num):
    global line_window, pages, page_number
    line_window[line_num] = line
    if len(line_window) == PAGE:
        add_page()

def add_page():
    global line_number, line_window, pages, page_number
    page_number += 1
    pages[page_number] = dict(line_window)
    line_window.clear()
    line_number = 0

def add_line():
    global char_window, line_number
    line_number += 1
    process_page( ''.join(char_window), line_number )
    char_window.clear()

def read_book(file_path):
    global char_window
    with open(file_path, 'r', encoding='utf-8') as fp:
        for line in fp:
            line = clean_line(line)
            if line.strip():
                for c in line:
                    process_char(c)
    if len(char_window) > 0:
        add_line()
    if len(line_window) > 0:
        add_page()

def process_books(*paths):
    for path in paths:
        print(f"Reading textfile at {path}")
        read_book( path )

def generate_code_book():
    global pages
    code_book = {}
    for page, lines in pages.items():
        for num, line in lines.items():
            for pos, char in enumerate(line):
                code_book.setdefault(char, []).append(f'{page}-{num}-{pos}')
    return code_book

def save(file_path, book):
    with open(file_path, 'w') as fp:
        # json.dump(book, fp, indent=4)
        json.dump(book, fp)

def load(file_path, *key_books, reverse=False):
    if os.path.exists(file_path):
        with open(file_path, 'r') as fp:
            return json.load(fp)
    else:
        process_books(*key_books)
        if reverse:
            save(file_path, pages)
            return pages
        else:
            code_book = generate_code_book()
            save(file_path, code_book)
            return code_book

def encrypt(code_book, message):
    cipher_text = []
    for char in message:
        index = newlib_prng() % (len(code_book[char]) - 1)
        cipher_text.append(code_book[char].pop(index))
    return '-'.join(cipher_text)

def decrypt(rev_code_book, ciphertext):
    plaintext = []
    for cc in re.findall(r'\d+-\d+-\d+', ciphertext):
        page, line, char = cc.split('-')
        plaintext.append(
            rev_code_book[page][line][int(char)])
    return ''.join(plaintext)

def main_menu():
    print("""1). Encrypt
2). Decrypt
3). Quit
""")
    return int(input("Make a selection [1,2,3]: "))

# I was working on an orbital simulation right before I started working on this, so I thought the wikipedia article that I've been burning into my eyes for the past few hours was a good source of text for this.
def main():
    key_books = ("./text/Wikipedia Orbital mechanics.txt",)
    code_book_path = 'code_books/dmdwp.txt'
    rev_code_book_path = 'code_books/dmdwp_r.txt'
    while True:
        try:
            choice = main_menu()
            match choice:
                case 1:
                    code_book = load(code_book_path, *key_books)
                    message = input("Please enter your secret message: ")
                    print(encrypt(code_book, message))
                    continue
                case 2:
                    rev_code_book = load(rev_code_book_path, *key_books, reverse=True)
                    message = input("Please enter your cipher text: ")
                    print(decrypt(rev_code_book, message))
                    continue
                case 3:
                    sys.exit(0)
        except ValueError as ve:
            print("Improper selection.")

if __name__ == '__main__':
    main()