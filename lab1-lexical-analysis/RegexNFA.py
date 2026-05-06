# a special symbol is an operator if it's prefixed by an even number of backslashes
# (odd number of backslashes means it's an escaped char and not an operator)
def is_operator(regex, idx):
    cnt = 0
    while idx - 1 >= 0 and regex[idx - 1] == '\\':
        cnt += 1
        idx -= 1
    
    return cnt % 2 == 0

class RegexNFA:
    num_states = 0
    transitions = {}    # format: transitions[(state, symbol)] = { next_state_1, next_state_2, ... }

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

    def check(self, string, initial):
        states = self.eps(set([initial]))
        for char in string:
            new_states = set()
            for state in states:
                if (state, char) in self.transitions.keys():
                    new_states.update(self.transitions[(state, char)])
            
            states = self.eps(new_states)
            
        return states

    # returns a "left" (initial) state and "right" (accept) state
    def convert(self, regex):
        choice_list = []
        bracket_cnt = 0
        current_choice = ""

        for i in range(len(regex)):
            current_choice += regex[i]
            if regex[i] == '(' and is_operator(regex, i):
                bracket_cnt += 1
            elif regex[i] == ')' and is_operator(regex, i):
                bracket_cnt -= 1
            elif bracket_cnt == 0 and regex[i] == '|' and is_operator(regex, i):
                choice_list.append(current_choice[:-1])     # [:-1] to not include the '|' char
                current_choice = ""
        
        if len(current_choice) > 0:
            choice_list.append(current_choice)
        
        left = self.add_state()
        right = self.add_state()

        if len(choice_list) > 1:
            for choice in choice_list:
                tmp_left, tmp_right = self.convert(choice)
                self.add_eps_transition(left, tmp_left)
                self.add_eps_transition(tmp_right, right)
        else:
            is_escaped = False
            last_state = left

            idx = 0
            while idx < len(regex):
                a, b = 0, 0
                if is_escaped:
                    is_escaped = False
                    trans_symbol = ''
                    if regex[idx] == 't':
                        trans_symbol = '\t'
                    elif regex[idx] == 'n':
                        trans_symbol = '\n'
                    elif regex[idx] == '_':
                        trans_symbol = ' '
                    else:
                        trans_symbol = regex[idx]

                    a = self.add_state()
                    b = self.add_state()
                    self.add_transition(a, b, trans_symbol)
                else:
                    if regex[idx] == '\\':
                        is_escaped = True
                        idx += 1
                        continue

                    if regex[idx] != '(':
                        a = self.add_state()
                        b = self.add_state()

                        if regex[idx] == '$':
                            self.add_eps_transition(a, b)
                        else:
                            self.add_transition(a, b, regex[idx])
                    else:
                        j = idx
                        bracket_cnt = 1
                        for i in range(idx + 1, len(regex)):
                            if regex[i] == '(':
                                bracket_cnt += 1
                            elif regex[i] == ')':
                                bracket_cnt -= 1
                                if bracket_cnt == 0:
                                    j = i
                                    break
                        
                        tmp_left, tmp_right = self.convert(regex[idx + 1:j])
                        a, b = tmp_left, tmp_right
                        idx = j

                # check repetition operator
                if idx + 1 < len(regex) and regex[idx + 1] == '*':
                    x, y = a, b
                    a = self.add_state()
                    b = self.add_state()
                    self.add_eps_transition(a, x)
                    self.add_eps_transition(y, b)
                    self.add_eps_transition(a, b)
                    self.add_eps_transition(y, x)
                    idx += 1
                
                self.add_eps_transition(last_state, a)
                last_state = b

                idx += 1
            
            self.add_eps_transition(last_state, right)

        return left, right


    # states are 0-indexed integers
    def add_state(self):
        self.num_states += 1
        return self.num_states - 1
    
    def add_transition(self, from_state, to_state, symbol):
        if (from_state, symbol) in self.transitions.keys():
            self.transitions[(from_state, symbol)].add(to_state)
        else:
            self.transitions[(from_state, symbol)] = set([to_state])
    
    def add_eps_transition(self, from_state, to_state):
        self.add_transition(from_state, to_state, "EMPTY")


'''
# for testing
if __name__ == '__main__':
    regex = input()
    string = input()
    nfa = RegexNFA()
    initial, accept = nfa.convert(regex)
    print(accept in nfa.check(string, initial))
'''