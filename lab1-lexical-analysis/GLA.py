import sys
import re
from dataclasses import dataclass

from RegexNFA import RegexNFA

@dataclass
class LexerAction:
    state: str
    regex: str
    args: [str]

def main():
    regular_defs = {}       # format: regular_defs[name] = regex
    lexer_states = []
    lexical_tokens = []
    lexer_actions = []
    
    ##
    ## input
    ##

    # regex for matching references within given regexes
    ref_regex = re.compile("\{[a-zA-Z]+?\}")
    rule_regex = re.compile("<([a-zA-Z\_]+)>(.+)")

    # resolve references between regular defs while reading them
    for line in sys.stdin:
        if line[0:2] == "%X":
            lexer_states = line.strip().split(" ")[1:]
            break
        
        name, regex = line.split(" ")
        name = name.strip("{}")
        regex = regex.strip()  

        while match := ref_regex.search(regex):
            left, right = match.span()
            ref_name = match.string[left + 1 : right - 1]
            regex = regex[:left] + "(" + regular_defs[ref_name] + ")" + regex[right:]

        regular_defs[name] = regex
    
    lexical_tokens = input().strip().split(" ")[1:]

    while True:
        try:
            rule_header = input()
        except EOFError:
            break

        state, regex = rule_regex.findall(rule_header)[0]
        args = []

        # resolve references in the same way as before
        while match := ref_regex.search(regex):
            left, right = match.span()
            ref_name = match.string[left + 1 : right - 1]
            regex = regex[:left] + "(" + regular_defs[ref_name] + ")" + regex[right:]
        
        for line in sys.stdin:
            if line[0] == '{':
                continue
            
            if line[0] == '}':
                break

            args.append(line.strip())

        lexer_actions.append(LexerAction(state, regex, args))

    ##
    ## NFA construction
    ##

    nfa = RegexNFA()
    state_pairs = []
    for action in lexer_actions:
        state_pairs.append(nfa.convert(action.regex))
    
    initial = nfa.add_state()
    for pair in state_pairs:
        nfa.add_eps_transition(initial, pair[0])

    # save NFA table to file which will be read by lexer.py
    with open("analizator/table.txt", "w") as table_file:
        # line 1: S_initial, S_2, S_3, ...
        for state in lexer_states:
            table_file.write(f"{state} ")
        table_file.write("\n")

        # line 2: token_1, token_2, ...
        for token in lexical_tokens:
            table_file.write(f"{token} ")
        table_file.write("\n")

        # lines 3, 4, ..., n: lexer actions
        # format: S_state|NFA_acc_state_idx|arg1|arg2|...
        # (separated by "|" because args can have spaces)
        # instead of storing the whole regex, we store the index
        # of the NFA state which represents that regex being recognized
        for i in range(len(lexer_actions)):
            table_file.write("|".join([lexer_actions[i].state, str(state_pairs[i][1])] + lexer_actions[i].args) + "\n")
        
        # line n + 1: initial NFA state
        table_file.write(f"#! {initial}\n")

        # lines n + 2, ...: NFA table
        # format: NFA_state symbol next_state_1 next_state_2 ...
        # symbol might be a special character which needs to be escaped!
        for left, right in nfa.transitions.items():
            space_fixed_symbol = '\\_' if left[1] == ' ' else left[1]
            table_file.write(f"{left[0]} {space_fixed_symbol} ".replace("\n", "\\n").replace("\t", "\\t"))
            for next_state in right:
                table_file.write(f"{next_state} ")
            table_file.write("\n")

        

if __name__ == "__main__":
    main()