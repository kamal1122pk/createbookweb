from operator import index

import fitz
import pdfplumber
import pytesseract
from PIL import Image
import io
from collections import Counter

path = r"C:\Users\HP\Downloads\48 Laws of Power.pdf"
doc = fitz.open(path)
page = doc[38]
pix = page.get_pixmap(dpi=300)
img = Image.open(io.BytesIO(pix.tobytes()))

# Save the image for viewing
# img.save("page26.png")

data = pytesseract.image_to_data(img, output_type=pytesseract.Output.DICT)

def calculate_base_height(data):
    heights = []

    for i, word in enumerate(data["text"]):
        if word.strip() != "":
            heights.append(data["height"][i])
    
    return Counter(heights).most_common(1)[0][0] if heights else None


def print_bold(headings):
    for heading in headings:
        print(f"\033[1m{heading}\033[0m", end=" ")

base_height = calculate_base_height(data)
print(f"Base Height: {base_height}")

was_heading = False
was_paragraph = False

headings = []

previous_y = None
previous_x = None

words = [[] for _ in range(28)]

def is_roman_numeral(s):
    roman_numerals = set("IVXLCDM")
    return all(char in roman_numerals for char in s)


def was_quote(word,start_x, end_x, img_width):
    print("printing from was_quote", word)
    print(word, start_x, end_x, img_width)
    print("image width * 0.3:", img.width * 0.3)
    print("start_x + end_x:", start_x + end_x)
    print("start_x + end_x < img_width * 0.3:", start_x + end_x < img_width * 0.3)
    print("end_x - start_x:", end_x - start_x)
    print("end_x - start_x < img_width * 0.3:", end_x - start_x < img_width * 0.3)

    if start_x is None or end_x is None:
        return False
    if start_x + end_x < img_width * 0.3:
        return True
    return False

def print_quote(i, index, data):
    temp_y_diff = None
    temp_previous_y = None
    words[index].append("<blockquote>")
    while i < len(data["text"]):
        word = data["text"][i]
        word_y = data["top"][i]
        if temp_previous_y is not None:
            temp_y_diff = word_y - temp_previous_y
            if temp_y_diff > base_height * 2.5:
                break
        if word.strip() != "" and data["conf"][i] > 70:
            words[index].append(word + " ")
        i += 1
        temp_previous_y = word_y
    words[index].append("</blockquote>\n")
    return i



# print(is_roman_numeral("XII"))  # True
# print(is_roman_numeral("I"))  # False
# raw metadata for debugging

def check_if_sidebar(i, img_width, data):
    temp_word_y = data["top"][i]
    while data["text"][i].strip() == "":
        i += 1
    start_x = data["left"][i]
    end_x = start_x + data["width"][i]
    temp_y_diff = None
    temp_previous_y = None
    while i < len(data["text"]):
        word = data["text"][i]
        if word.strip() != "" and data["conf"][i] > 70:
            print(word)
            temp_word_y = data["top"][i]
            if temp_previous_y is not None:
                temp_y_diff = temp_word_y - temp_previous_y
            temp_previous_y = temp_word_y

            if temp_y_diff is not None and temp_y_diff >= base_height :
                print("break", data["text"][i], end_x, temp_y_diff)
                break
            end_x += data["left"][i] + data["width"][i]
            print("running", data["text"][i], end_x, temp_y_diff)
        i += 1

    if start_x + end_x / 2 < img_width * 0.25 or start_x + end_x / 2 > img_width * 0.75:
        print("identified sidebar", start_x, end_x, img_width, start_x + end_x / 2, img_width * 0.25, img_width * 0.75)
        return True
    
    return False

def print_sidebar(i, index, data):
    words[index].append("<aside>")
    temp_word_y = data["top"][i]
    temp_previous_y = None
    temp_y_diff = None
    while i < len(data["text"]):
        temp_previous_y = temp_word_y
        temp_word_y = data["top"][i]
        temp_y_diff = abs(temp_word_y - temp_previous_y)
        if temp_y_diff is not None and temp_y_diff > img.height * 0.3:
            break
        word = data["text"][i]
        word_y = data["top"][i]
        if word.strip() != "" and data["conf"][i] > 70:
            words[index].append(word + " ")
        i += 1

    words[index].append("</aside>\n")
    return i

page = doc[35]
img = Image.open(io.BytesIO(page.get_pixmap(dpi=300).tobytes()))
data = pytesseract.image_to_data(img, output_type=pytesseract.Output.DICT)
index = 0
for i in range(len(data["text"])):
    print(f"Word: '{data['text'][i]}', Height: {data['height'][i]}, Y: {data['top'][i]}, X: {data['left'][i]}, Confidence: {data['conf'][i]}, Width: {data['width'][i]}")
img.save("page32.png")
i = 0
sidebar = check_if_sidebar(i, img.width, data)
if sidebar:
    i = print_sidebar(i, index, data)
while i < len(data["text"]):
    word = data["text"][i]
    if word.strip() != "" and data["conf"][i] > 70:  # Filter out low-confidence words
        word_height = data["height"][i]
        word_y = data["top"][i]
        word_x = data["left"][i]


        if word_height > base_height * 2 or (word == word.upper() and ((word.isalpha() and not is_roman_numeral(word) and len(word) > 1) or was_heading)) or word == "Interpretation":
            if word == "ing":
                print("I ran from heading check", was_paragraph, was_heading)
            if was_paragraph:
                words[0].append("</p>\n")
                was_paragraph = False
            if not was_heading:
                words[0].append("<h1>")
            words[0].append(word + " ")
                # print(f"Identified heading: {word} (Height: {word_height}, Y: {word_y})")
            if word.isdigit():
                words[0].append("</h1>\n")
                was_heading = False
            else:
                was_heading = True
            i += 1
            continue
        elif was_heading:
            was_heading = False
            words[0].append("</h1>\n")
                # print_bold(headings)
                # print()
                # headings = []
        if previous_y is not None:
            y_diff = word_y - previous_y

            if y_diff > img.height * 0.3:
                i = print_sidebar(i, index, data)
                previous_y = None
                previous_x = None
                i += 1
                continue

            if previous_x is not None and previous_x * 1.18 < word_x and y_diff >= base_height * 2:
                if was_paragraph:
                    words[0].append("</p>\n")
                i = print_quote(i, index, data)
                previous_y = None
                previous_x = None
                i += 1
                continue

            if y_diff < base_height * 2.5:
                if y_diff >= base_height and previous_x is not None and previous_x * 1.1 < word_x:
                    if was_paragraph:
                        words[0].append("</p>\n")
                    words[0].append("<p>")
                        # print() # Check for same line based on Y position
                if not was_paragraph:
                    words[0].append("<p>")
                    was_paragraph = True
                    # print(word, end=" ")

                words[0].append(word + " ")
                    
                if y_diff >= base_height and y_diff < base_height * 2:
                        # print("I ran")
                    previous_x = word_x
                        # if word_x == 147:
                        #     print("I ran from x check", word, was_paragraph, was_heading, word_y, previous_y, word_x, previous_x, y_diff)
                        # print(previous_x, word_x, end=" ")
            else:
                if was_paragraph:
                    words[0].append("</p>\n<p>")
                else:
                    words[0].append("<p>")
                    was_paragraph = True
                words[0].append(word + " ")
                    # print("(else ran)")
                    # print()  # Print a newline
                    # print(word, end=" ")
        else:
            words[0].append("<p>")
            words[0].append(word + " ")
            was_paragraph = True
        previous_y = word_y
    i += 1
# for index in range(33, 34):
#     page = doc[index]
#     img = Image.open(io.BytesIO(page.get_pixmap(dpi=300).tobytes()))
#     data = pytesseract.image_to_data(img, output_type=pytesseract.Output.DICT)
#     for i in range(len(data["text"])):
#         word = data["text"][i]
#         if word.strip() != "" and data["conf"][i] > 70:  # Filter out low-confidence words
#             word_height = data["height"][i]
#             word_y = data["top"][i]
#             word_x = data["left"][i]

#             if word_height > base_height * 2 or (word == word.upper() and ((word.isalpha() and not is_roman_numeral(word) and len(word) > 1) or was_heading)) or word == "Interpretation":
#                 if word == "ing":
#                     print("I ran from heading check", was_paragraph, was_heading)
#                 if was_paragraph:
#                     words[index - 32].append("</p>\n")
#                     was_paragraph = False
#                 if not was_heading:
#                     words[index - 32].append("<h1>")
#                 words[index - 32].append(word + " ")
#                 # print(f"Identified heading: {word} (Height: {word_height}, Y: {word_y})")
#                 if word.isdigit():
#                     words[index - 32].append("</h1>\n")
#                     was_heading = False
#                 else:
#                     was_heading = True
#                 continue
#             elif was_heading:
#                 was_heading = False
#                 words[index - 32].append("</h1>\n")
#                 # print_bold(headings)
#                 # print()
#                 # headings = []
#             if previous_y is not None:
#                 y_diff = word_y - previous_y
#                 if y_diff < base_height * 2.5:
#                     if y_diff >= base_height and previous_x is not None and previous_x * 1.1 < word_x:
#                         if was_paragraph:
#                             words[index - 32].append("</p>\n<p>")
#                         else:
#                             words[index - 32].append("<p>")
#                         # print() # Check for same line based on Y position
#                     if not was_paragraph:
#                         words[index - 32].append("<p>")
#                         was_paragraph = True
#                     # print(word, end=" ")

#                     if y_diff >= base_height and i > 0:
#                         if was_quote(previous_x, data["left"][i-1], img.width):
#                             i = print_quote(previous_x, i, index, data)
#                             words[index - 32].append("<p>")
#                     words[index - 32].append(word + " ")
                    
#                     if y_diff >= base_height and y_diff < base_height * 2:
#                         # print("I ran")
#                         previous_x = word_x
#                         # if word_x == 147:
#                         #     print("I ran from x check", word, was_paragraph, was_heading, word_y, previous_y, word_x, previous_x, y_diff)
#                         # print(previous_x, word_x, end=" ")
#                 else:
#                     if was_paragraph:
#                         words[index - 32].append("</p>\n<p>")
#                     else:
#                         words[index - 32].append("<p>")
#                         was_paragraph = True
#                     words[index - 32].append(word + " ")
#                     # print("(else ran)")
#                     # print()  # Print a newline
#                     # print(word, end=" ")
#             else:
#                 words[index - 32].append("<p>")
#                 words[index - 32].append(word + " ")
#                 was_paragraph = True
#             previous_y = word_y
#     previous_y = None
#     previous_x = None


if was_paragraph:
    words[len(words) - 1].append("</p>\n")
else:
    words[len(words) - 1].append("</h1>\n")

for i in range(len(words)):
    with open(f"output_page_{i}.html", "w", encoding="utf-8") as f:
        f.write("".join(words[i]))
        if (i < len(words) - 1):
            f.write(f"<a href='output_page_{i+1}.html'>Next Page</a>" if i + 1 < len(words) else "")




with pdfplumber.open(r"C:\Users\HP\Downloads\48 Laws of Power.pdf") as pdf:
    page = pdf.pages[24]
    text = page.extract_text()
    if not text:
        print("No text found on the page.")
    else:
        print(text)
doc = fitz.open(r"C:\Users\HP\Downloads\48 Laws of Power.pdf")
if doc:
    print("PDF file opened successfully.")
    print(f"Number of pages: {doc.page_count}")
    print(doc)
page = doc[100]
print(page)
print(page.get_text())

blocks = page.get_text("blocks")
for block in blocks:
    print(f"Block Type: {block['type']}")
    for line in block.get("lines", []):
        print(f"Line: {line['text']}")
        for span in line.get("spans", []):
            text = span["text"]
            size = span["size"]
            font = span["font"]
            print(f"Text: {text}, Size: {size}, Font: {font}")

print("Hello, welcome to the book store!")