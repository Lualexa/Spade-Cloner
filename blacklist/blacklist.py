from blacklist.terms import blacklisted


def is_blacklisted(msg: str) -> bool:
    for word in blacklisted:
        try:
            index: int = msg.index(word.strip())

            # Word if strict so we instantly return true
            if word == word.strip():
                return True

            if index + len(word) == len(msg) and word[-1] == " ":
                word = word[:-1]

            if index == 0 and word[0] == " ":
                word = word[1:]
            
            if index + len(word) == len(msg):
                return msg[index-1] == " "

            if word in msg:
                return True

        except ValueError:
            continue # Not indexed in message

    return False