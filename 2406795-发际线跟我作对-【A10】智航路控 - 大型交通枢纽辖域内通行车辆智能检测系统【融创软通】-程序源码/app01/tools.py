import random
import string


def creatcode():
    chars=string.ascii_letters+string.digits
    return "".join(random.choice(chars) for _ in range(5))  # 正确用法

def comparecode(code1,code2):
    if code1==code2:
        return 1
    return 0
