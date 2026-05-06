import sys
from dataclasses import dataclass

@dataclass
class LexerAction:
    lexer_state: str
    nfa_accept_state: int
    args: [str]

class NFA:
    transitions = {}            # format: transitions[(state, symbol)] = { next_state_1, next_state_2, ... }
    initial_state = None
    current_states = set()
    regex_accept_states = {}    # format: regex_accept_states[state] = (rule_idx, rule_state_req)

    def eps(self, states):
        ret = set(states)
        while True:
            cnt = len(ret)
            new_ret = set(ret)
            for st in ret:
                if (st, 'EMPTY') in self.transitions.keys():
                    new_ret.update(self.transitions[(st, 'EMPTY')])
            
            if len(new_ret) == cnt:
                break
            
            ret = new_ret

        return ret
    
    def read(self, char):
        new_states = set()
        for state in self.current_states:
            if (state, char) in self.transitions.keys():
                new_states.update(self.transitions[(state, char)])
        self.current_states = self.eps(new_states)

    # returns the index of the first recognized regex
    # (the one that is listed first among the rules)
    def accept_type(self, lexer_state):
        ret = None
        for state, (rule_idx, rule_state_req) in self.regex_accept_states.items():
            if state in self.current_states and (ret == None or rule_idx < ret) and rule_state_req == lexer_state:
                ret = rule_idx
        return ret

    def reset(self):
        self.current_states = self.eps(set([self.initial_state]))

def main():
    source = ""
    for line in sys.stdin:
        source += line

    lexer_states = None
    lexical_tokens = None
    lexer_actions = []
    initial_nfa_state = None

    auto = NFA()

    # read lexer definition from file
    with open("table.txt", "r") as table_file:
        lexer_states = table_file.readline().split()
        lexical_tokens = table_file.readline().split()

        action_idx = 0
        for line_str in table_file:
            if line_str[0:2] == "#!":
                auto.initial_state = int(line_str[2:].strip())
                break
            
            line = line_str.strip().split("|")
            lexer_actions.append(LexerAction(line[0], int(line[1]), line[2:]))

            auto.regex_accept_states[int(line[1])] = (action_idx, line[0])
            action_idx += 1

        for line_str in table_file:
            line = line_str.strip().split()
            auto.transitions[(int(line[0]), line[1].replace("\\n", "\n").replace("\\t", "\t").replace("\\_", " "))] = set(map(int, line[2:]))

        # print(lexer_states)
        # print(lexical_tokens)
        # print(lexer_actions)
        # print(auto.initial_state)
        # print(auto.transitions)

    # main algorithm variables

    current_lexer_state = lexer_states[0]

    line_num = 1
    start = 0
    current_idx = 0
    end_of_match = -1
    match_type = None
    match_line = None

    auto.reset()

    while current_idx < len(source):
        char = source[current_idx]

        auto.read(char)
        #print(f"read {char}")
        #print(f"R = {auto.current_states}")

        #print(f"read char {char}, current_idx={current_idx}, nfa states {auto.current_states}")
        #print(f"current lexer state: {current_lexer_state}")

        tmp = auto.accept_type(current_lexer_state)
        if tmp != None:
            end_of_match = current_idx
            match_type = tmp
            match_line = line_num
            current_idx += 1
        else:
            if len(auto.current_states) == 0:
                if match_type == None:
                    # print(f"Error: {source[start]} at index {start}")
                    start += 1
                    current_idx = start
                else:
                    recognized_token = lexer_actions[match_type].args[0]
                    
                    for arg in lexer_actions[match_type].args[1:]:
                        arg_split = arg.split()
                        if arg_split[0] == "NOVI_REDAK":
                            line_num += 1
                        elif arg_split[0] == "UDJI_U_STANJE":
                            current_lexer_state = arg_split[1]
                        elif arg_split[0] == "VRATI_SE":
                            count = int(arg_split[1])
                            end_of_match = start + count - 1

                    # print(f"{match_type} ({recognized_token}) {match_line} {source[start:end_of_match + 1]} (args: {lexer_actions[match_type].args})")
                    if recognized_token != "-":
                        print(f"{recognized_token} {match_line} {source[start:end_of_match + 1]}")

                    match_type = None
                    match_line = None
                    start = end_of_match + 1
                    current_idx = start
                auto.reset()
            else:
                current_idx += 1


if __name__ == "__main__":
    main()