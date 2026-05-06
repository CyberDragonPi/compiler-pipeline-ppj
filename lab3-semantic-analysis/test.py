from dataclasses import dataclass

@dataclass
class Test:
    x: str
    y: [str]

a = Test("a", ["hello", "world"])
b = Test("b", ["hello", "world"])

print(a == b)