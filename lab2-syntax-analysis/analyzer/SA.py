import sys

class Token:
    def __init__(self, token_type, line, token_value):
        self.token_type = token_type
        self.line = line
        self.token_value = token_value
        self.children = []

    def print_tree(self):
        self.__print_tree(0)

    def __print_tree(self, indent):
        print(" " * indent + self.token_type, end="")
        if self.token_value != None:
            print(f" {self.line} {self.token_value}")
        else:
            print()
        
        for child in self.children:
            child.__print_tree(indent + 1)

def main():
    # new state table
    # format: 
    #   new_state[(current_state, nonterminal)] = next_state
    new_state = {}

    # actions table
    # format: 
    #   actions[(current_state, input_symbol)] = ("SHIFT", next_state) | ("REDUCE", left_side, [right_side])
    # where left_side and [right_side] represent the production
    #   left_side ::= right_side[0] right_side[1] ... right_side[n - 1]
    actions = {}

    # synchronization symbol
    syn_symbol = None

    # load LR(1) table
    with open("table.txt", "r") as tableFile:
        mode = None
        for l in tableFile:
            line = l.strip()
            if line[0] == '%':
                if line[1:4] == "Syn":
                    syn_symbol = line.split()[1:]
                else:
                    mode = line[1:]
                
                continue

            if mode == "new_state":
                current_s, nterm, new_s = line.split()
                key = (int(current_s), nterm)
                val = int(new_s)

                if key in new_state.keys():
                    print(f"Error: Duplicate entry for {key} in new_state table")
                    return
                
                new_state[key] = val

            elif mode == "actions":
                items = line.split()
                current_s = int(items[0])
                input_symbol = items[1]
                action = items[2]
                argument = (int(items[3]) if action == "SHIFT" else items[3:])

                key = (current_s, input_symbol)
                val = (action, argument)

                if key in actions.keys():
                    print(f"Error: Duplicate entry for {key} in actions table")
                    return
                
                actions[key] = val
            
            else:
                print(f"Invalid mode \"{mode}\"")
                return
            

    # read tokens from input
    token_array = []
    for line in sys.stdin:
        t_type, t_line, t_value = line.strip().split(" ", 2)
        token_array.append(Token(t_type, int(t_line), t_value))

    # LR parser stack
    # format:
    #   lr_stack = (bottom)  [<S>, s1, <NT2>, s2, <NT3>, s3, ...]  (top)
    lr_stack = [Token("<S>", None, None), 0]
    
    current_index = 0
    root = None
    error_flag = False

    while len(lr_stack) > 0:
        current_token = (Token("EMPTY", token_array[-1].line, "EMPTY") if current_index >= len(token_array) else token_array[current_index])
        current_state = lr_stack[-1]
        key = (current_state, current_token.token_type)

        if error_flag:
            if not current_token.token_type in syn_symbol:
                if current_token.token_type == "EMPTY":
                    print("Error: Reached EOF before syn, giving up")
                    return

                current_index += 1
                continue
            else:
                while len(lr_stack) > 0:
                    current_state = lr_stack[-1]
                    key = (current_state, current_token.token_type)

                    if key in actions.keys():
                        break

                    lr_stack.pop()  # pop the state
                    lr_stack.pop()  # pop the symbol
                
                error_flag = False
                print("After error recovery, stack is: ")
                print([x if type(x) == int else x.token_type for x in lr_stack])
                print()

        #print([x if type(x) == int else x.token_type for x in lr_stack])
        #print(key)
        #input()

        if not key in actions.keys():
            '''print(f"Error: Unexpected token {current_token.token_type} ({current_token.token_value}) on line {current_token.line}")
            print(f"No action defined for {key}")
            print("Expected one of the following: ", end="")
            for k, v in actions.items():
                if k[0] == current_state:
                    print(k[1], end=" ")
            print("\n")'''

            error_flag = True
            continue

        action = actions[key]
        if action[0] == "ACCEPT":
            # print("Parsing successful!")
            root = lr_stack[-2]
            break

        if action[0] == "SHIFT":
            lr_stack.append(current_token)
            lr_stack.append(action[1])
            current_index += 1

        elif action[0] == "REDUCE":
            left_symbol = Token(action[1][0], None, None)
            if len(action[1]) == 1:
                left_symbol.children.append(Token("$", None, None))

            for symbol in list(reversed(action[1]))[:-1]:
                lr_stack.pop()          # pop the state
                tmp = lr_stack.pop()    # pop the symbol
                if tmp.token_type != symbol:
                    print(f"Error: Failed to reduce {action[1]}, expected {symbol}, but found {tmp}")
                    return
                
                left_symbol.children.append(tmp)
            
            left_symbol.children.reverse()
            
            key = (lr_stack[-1], left_symbol.token_type)
            if not key in new_state.keys():
                print(f"Error: Undefined new state for combination {key}")
                # todo: error recovery
                return

            val = new_state[key]    

            lr_stack.append(left_symbol)
            lr_stack.append(val)

        else:
            print("Error: Invalid action type")
            return
    
    if root == None:
        print("Error: Parsing failed")
    else:
        root.print_tree()

if __name__ == "__main__":
    main()