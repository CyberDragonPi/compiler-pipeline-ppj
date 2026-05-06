import sys
import copy
import os

class Relations:
    #For given nonterminal symbol, return all possible most left symbols in its productions
    #Fixed bug 17.11
    @staticmethod
    def directlyStartsWith(left_side, productions, nonterminal_generate_empty):
        starting_symbols = set()

        for right_side in productions[left_side]:
            if right_side != tuple("$"):
                for idx in range(len(right_side)):
                    starting_symbols.add(copy.deepcopy(right_side[idx]))

                    if right_side[idx] not in nonterminal_generate_empty:
                        break
        
        return copy.deepcopy(starting_symbols)


    #For all nonterminal symbol, find all possible direct and transitive most left terminal symbols
    #Fixed bug 17.11.
    @staticmethod
    def nonterminalStartsWith(nonterminal_symbols, directly_starts_with):
        starting_symbols = copy.deepcopy(directly_starts_with)
        #print(starting_symbols)
        #sys.exit()

        while True:
            temporary_starting_symbols = copy.deepcopy(starting_symbols)
            for symbol in nonterminal_symbols:
                #print({symbol})
                #sys.exit()
                starting_symbols[symbol].update({copy.deepcopy(symbol)})
                #print(starting_symbols[symbol])
                #sys.exit()
                for symbol_to_swap in directly_starts_with[symbol]:
                    #print([symbol_to_swap])
                    if symbol_to_swap in nonterminal_symbols and symbol_to_swap != symbol:
                        starting_symbols[symbol].update(copy.deepcopy(starting_symbols[symbol_to_swap]))
                        starting_symbols[symbol].discard(copy.deepcopy(symbol_to_swap))
                        #print(starting_symbols[symbol])
                    else:
                        starting_symbols[symbol].update(copy.deepcopy([symbol_to_swap]))
                        #print(starting_symbols[symbol])
                        #sys.exit()
                        
            if temporary_starting_symbols == starting_symbols:
                break
                        
        for symbol in nonterminal_symbols:
            for symbol_to_discard in starting_symbols:
                if symbol_to_discard in nonterminal_symbols:
                    starting_symbols[symbol].discard(copy.deepcopy(symbol_to_discard))
            
        return copy.deepcopy(starting_symbols)


    #For a given production, find all possible direct and transitive most left terminal symbols
    #Fixed bug 17.11.
    @staticmethod
    def productionStartsWith(production, nonterminal_symbols, nonterminal_starts_with, nonterminal_generate_empty):
        production_starting_symbols = set()
        #print(production)

        for idx in range(len(production)):
            if production[idx] not in nonterminal_symbols:
                if production[idx] != '$':
                    #print("Index: ", idx, production[idx])
                    start_length = len(production_starting_symbols)
                    production_starting_symbols.update(copy.deepcopy([production[idx]]))

                break

            else:
                production_starting_symbols.update(copy.deepcopy(nonterminal_starts_with[production[idx]]))

                if production[idx] not in nonterminal_generate_empty:
                    break
            
        return copy.deepcopy(production_starting_symbols)
    

    #For given nonterminal symbol, determine whether there is an epsilon production
    @staticmethod
    def hasEpsilonProduction(left_side, productions):
        #print(productions[left_side])
        if tuple("$") in productions[left_side]:
            return True

        return False


    #For given array of terminal or nonterminal symbols, decide whether they can generate an empty array
    def arrayCanGenerateEmpty(array, nonterminal_generate_empty):
        #print(array, nonterminal_generate_empty)
        for symbol in array:
            if symbol not in nonterminal_generate_empty:
                #print(symbol, "is not empty symbol")
                return False

        #print(array, " can generate empty array")
        return True
    
    
    #Find all nonterminal symbols in grammar that can generate empty arrays
    @staticmethod
    def nonterminalCanGenerateEmpty(nonterminal_symbols, productions, nonterminal_with_epsilon):
        nonterminal_generate_empty = copy.deepcopy(nonterminal_with_epsilon)
        
        while True:
            found = False
            for symbol in nonterminal_symbols:
                if symbol in nonterminal_generate_empty:
                    continue

                for production in productions[symbol]:
                    empty_production = True
                    for generated_symbol in production:
                        if generated_symbol not in nonterminal_generate_empty:
                            empty_production = False
                            break
                        
                    if empty_production == True:
                        found = True
                        nonterminal_generate_empty.add(copy.deepcopy(symbol))
                        break

            if found == False:
                break
            
        return copy.deepcopy(nonterminal_generate_empty)

    

class Automaton:
    @staticmethod
    def epsilonNFADFS(new_LR_item_starts, LR_items_starts, transitions_starts, productions, nonterminal_symbols, nonterminal_starts_with, nonterminal_generate_empty):
        lr_item_base = copy.deepcopy(new_LR_item_starts[0:3])
        LR_items_starts.add(copy.deepcopy(new_LR_item_starts))
        #print(new_LR_item_starts)

        #First check whether it is possible to move dot right
        if len(lr_item_base[2]) > 0:
            next_left = copy.deepcopy(lr_item_base[0])
            next_right_before_dot = tuple(copy.deepcopy(lr_item_base[1]) + tuple([copy.deepcopy(lr_item_base[2][0])]))
            next_right_after_dot = copy.deepcopy(lr_item_base[2][1:])
            next_starts = copy.deepcopy(new_LR_item_starts[3])

            next_lr_item_starts = tuple([copy.deepcopy(next_left), copy.deepcopy(next_right_before_dot), copy.deepcopy(next_right_after_dot), copy.deepcopy(next_starts)])
            transition = copy.deepcopy(new_LR_item_starts) + tuple([copy.deepcopy(lr_item_base[2][0])])


            if transition not in transitions_starts:
                transitions_starts[transition] = set()

            transitions_starts[transition].add(copy.deepcopy(next_lr_item_starts))

            if next_lr_item_starts not in LR_items_starts:
                LR_items_starts, transitions_starts = Automaton.epsilonNFADFS(next_lr_item_starts, LR_items_starts, transitions_starts, productions, nonterminal_symbols, nonterminal_starts_with, nonterminal_generate_empty)

            #print(transition)
            #print(next_lr_item_starts)

            #print("Possible epsilon transition: ", lr_item_base)
            current_symbol = copy.deepcopy(lr_item_base[2][0])
            #print("Trenutni simbol: ", current_symbol)
            if current_symbol in productions:
                for right_side in productions[current_symbol]:
                    next_left = copy.deepcopy(current_symbol)
                    next_right_before_dot = tuple()
                    next_right_after_dot = tuple(copy.deepcopy(right_side))
                    next_starts = list()

                    if len(lr_item_base[2]) <= 1:
                        beta = tuple()

                    else:
                        beta = copy.deepcopy(lr_item_base[2][1:])

                    next_starts.extend(list(Relations.productionStartsWith(beta, nonterminal_symbols, nonterminal_starts_with, nonterminal_generate_empty)))

                    if Relations.arrayCanGenerateEmpty(beta, nonterminal_generate_empty) == True:
                        next_starts.extend(copy.deepcopy(new_LR_item_starts[3]))
                    
                    next_starts.sort()
                    next_starts = list(set(copy.deepcopy(next_starts)))
                    next_starts = tuple(copy.deepcopy(next_starts))
                    next_lr_item_starts = tuple([copy.deepcopy(next_left), copy.deepcopy(next_right_before_dot), copy.deepcopy(next_right_after_dot), copy.deepcopy(next_starts)])

                    #print("Preko epsilona: ", next_lr_item_starts)
                    
                    transition = tuple(new_LR_item_starts + ('EMPTY',))

                    if transition not in transitions_starts:
                        transitions_starts[transition] = set()

                    transitions_starts[transition].add(copy.deepcopy(next_lr_item_starts))
                    #print(transition)
                        
                    if next_lr_item_starts not in LR_items_starts:
                        LR_items_starts, transitions_starts = Automaton.epsilonNFADFS(next_lr_item_starts, LR_items_starts, transitions_starts, productions, nonterminal_symbols, nonterminal_starts_with, nonterminal_generate_empty)
        

        return LR_items_starts, transitions_starts

    @staticmethod
    def grammarToEpsilonNFA(start_nonterminal_symbol, nonterminal_symbols, terminal_symbols, productions):
        new_start_symbol = "<#S>"
        nonterminal_symbols.add(copy.deepcopy(new_start_symbol))
        productions[new_start_symbol] = set()
        productions[new_start_symbol].add(tuple([copy.deepcopy(start_nonterminal_symbol)]))
        nonterminal_with_epsilon = set()
        nonterminal_generate_empty = set()


        #print(nonterminal_symbols)
        #print(terminal_symbols)
        #sys.exit()
        #Find all nonterminal symbols with epsilon productions
        for symbol in nonterminal_symbols:
            if Relations.hasEpsilonProduction(symbol, productions):
                nonterminal_with_epsilon.add(copy.deepcopy(symbol))
                
        nonterminal_generate_empty = Relations.nonterminalCanGenerateEmpty(copy.deepcopy(nonterminal_symbols), copy.deepcopy(productions), copy.deepcopy(nonterminal_with_epsilon))
        
        directly_starts_with = dict()
        for symbol in nonterminal_symbols:
            directly_starts_with[copy.deepcopy(symbol)] = Relations.directlyStartsWith(copy.deepcopy(symbol), copy.deepcopy(productions), copy.deepcopy(nonterminal_generate_empty))

        #for nonterminal in directly_starts_with:
        #    print(directly_starts_with[nonterminal])
        #sys.exit()

        nonterminal_starts_with = Relations.nonterminalStartsWith(nonterminal_symbols, directly_starts_with)

        #for nonterminal in nonterminal_starts_with:
        #    print(nonterminal_starts_with[nonterminal])

        #sys.exit()

        #print(nonterminal_generate_empty)
        #print(directly_starts_with)
        #print(nonterminal_starts_with)
        #LR_items = set() #each element of set is tuple like (left_side, right_side_before_dot, right_side_after_dot)
        #transitions = dict() # transition[(left_side, right_side_before_dot, right_side_after_dot, symbol)] = {(left_side, right_side_before_dot, right_side_after_dot)}
        
        LR_items_starts = set() #each element of set is tuple like (left_side, right_side_before_dot, right_side_after_dot, starts)
        transitions_starts = dict() # transition[(left_side, right_side_before_dot, right_side_after_dot, starts, symbol)] = {(left_side, right_side_before_dot, right_side_after_dot, starts)}

        #Add all possible LR items and transitions between them when reading a symbol
        #Sets "starts" will be added later to each item (instead of True)
        #for left_side in productions:
        #    for production in productions[left_side]:
        #        if production != ('$',):
        #            for idx in range(len(production)):
        #                LR_items.add(tuple([copy.deepcopy(left_side), copy.deepcopy(production[:idx]), copy.deepcopy(production[idx:])]))    
        #                LR_items.add(tuple([copy.deepcopy(left_side), copy.deepcopy(production[:idx + 1]), copy.deepcopy(production[idx + 1:])]))
        #                                   
        #                if tuple([copy.deepcopy(left_side), copy.deepcopy(production[:idx]), copy.deepcopy(production[idx:]), copy.deepcopy(production[idx])]) not in transitions:
        #                    transitions[tuple([copy.deepcopy(left_side), copy.deepcopy(production[:idx]), copy.deepcopy(production[idx:]), copy.deepcopy(production[idx])])] = set()
                            
        #                transitions[tuple([copy.deepcopy(left_side), copy.deepcopy(production[:idx]), copy.deepcopy(production[idx:]), copy.deepcopy(production[idx])])].add(tuple([copy.deepcopy(left_side), copy.deepcopy(production[:idx + 1]), copy.deepcopy(production[idx + 1:])]))
        #        else:
        #            LR_items.add(tuple([copy.deepcopy(left_side), copy.deepcopy(tuple()), copy.deepcopy(tuple())]))

        #print(transitions)
        #print(LR_items)
        #print(LR_items)
        #Add all possible epsilon transitions between LR items

        #print(productions)
        new_LR_item_starts = 0
        #Build sets starts for every LR item, based on rules
        #First build for starting item, and after that for every other using recursion
        for lr_item in productions:
            if lr_item == "<#S>":
                new_LR_item_starts = tuple([copy.deepcopy(lr_item), tuple(), tuple([copy.deepcopy(start_nonterminal_symbol)]), copy.deepcopy(tuple(["EMPTY", ]))])
                LR_items_starts.add(new_LR_item_starts)
                break

        #print(new_LR_item_starts)
        #sys.exit()
        #print(LR_items_starts)

        LR_items_starts, transitions_starts = Automaton.epsilonNFADFS(new_LR_item_starts, LR_items_starts, transitions_starts, productions, nonterminal_symbols, nonterminal_starts_with, nonterminal_generate_empty)                        

        return LR_items_starts, transitions_starts
    

    #For given LR_item in FA, calculate its epsilon closure
    @staticmethod
    def calculateEpsilonClosure(LR_item_starts, transitions_starts):
        epsilon_closure = set()
        epsilon_closure.add(LR_item_starts)
        #print(epsilon_closure)
        while True:
            before_number_items = len(epsilon_closure)
            elements_to_add = set()
            
            for transition in transitions_starts:
                #print(transition, transitions_starts[transition])
                if transition[4] == "EMPTY" and (transition[0:4] in epsilon_closure or transition[0:4] in elements_to_add):
                    for end_item in transitions_starts[transition]:
                        elements_to_add.add(end_item)

            epsilon_closure.update(elements_to_add)
            after_number_items = len(epsilon_closure)

            if after_number_items <= before_number_items:
                break

        #print(LR_item_starts, epsilon_closure)
        #print("----------------------")
        return epsilon_closure
    

    #Convert given epsilon NFA to equivalent DFA
    @staticmethod
    def epsilonNFAToDFA(LR_items_starts, transitions_starts, nonterminal_symbols, terminal_symbols):
        states = set()
        symbols = nonterminal_symbols.union(terminal_symbols)
        states_LR_items = dict() #states_LR_items[n] = {lr_item_1, lr_item_2,...}
        DFA_transitions = dict() #DFA_transitions(n, symbol) = n2
        epsilon_closure = dict()  #epsilonClosure(lr_item_1) = {lr_item_1, lr_item_2, ...}

        #First we calculate epsilon-closure for start state, and after that for every other state
        for lr_item in LR_items_starts:
            if lr_item[0] == "<#S>" and len(lr_item[1]) == 0:
                epsilon_closure[lr_item] = set()
                epsilon_closure[lr_item].update(Automaton.calculateEpsilonClosure(lr_item, transitions_starts))
                states_LR_items[0] = epsilon_closure[lr_item]
                states.add(0)
                break

        for lr_item in LR_items_starts:
            if lr_item not in epsilon_closure:
                epsilon_closure[lr_item] = set()
                epsilon_closure[lr_item].update(Automaton.calculateEpsilonClosure(lr_item, transitions_starts))


        #print(states_LR_items, states)
        #For every state in DFA, calculate epsilon-closure of all of its possible transitions
        #If the end state does not exist, create it and add transition(and mark that)
        #If it does exist, and transition does not exist, create transition (and mark that)
        #If end epsilon closure is void, save end state as -1, otherwise as state number 
        n = 1
        added_transition = True
        
        while added_transition == True:
            added_transition = False

            for state in states:
                start_epsilon_closure = states_LR_items[state]
                added_state = False

                for symbol in symbols:
                    if (state, symbol) not in DFA_transitions:
                        added_transition = True
                        possible_end_items = set()

                        for transition in transitions_starts:
                            if symbol == transition[4] and transition[0:4] in start_epsilon_closure:
                                for end_item in transitions_starts[transition]:
                                    possible_end_items.add(end_item)

                        end_epsilon_closure = set()

                        for possible_end in possible_end_items:
                            end_epsilon_closure.update(Automaton.calculateEpsilonClosure(possible_end, transitions_starts))

                        if len(end_epsilon_closure) == 0:
                            DFA_transitions[state, symbol] = -1

                        else:
                            state_number = -1

                            for end_state in states:
                                if states_LR_items[end_state] == end_epsilon_closure:
                                    state_number = end_state
                                    break

                            if state_number != -1:
                                DFA_transitions[state, symbol] = state_number

                            else:
                                DFA_transitions[state, symbol] = n
                                states_LR_items[n] = end_epsilon_closure
                                states.add(n)
                                added_state = True
                                n = n + 1

                if added_state == True:
                    break

        #for state in states:
        #    print(state, states_LR_items[state])

        #for DFA_transition in DFA_transitions:
        #    print(DFA_transition, " -> ", DFA_transitions[DFA_transition])
        return states, states_LR_items, DFA_transitions


    #For given LR complete item, restore it to base production
    def mergeCompleteProduction(lr_item):
        current_production = tuple([lr_item[0]])
        
        if len(lr_item[1]) == 0:
            current_production = current_production + tuple('$')
            
        elif len(lr_item[1]) == 1:
            current_production = current_production + tuple(lr_item[1])

        else:
            current_production = current_production + tuple(lr_item[1])

        return current_production

            
    def DFAToLRParser(states, states_LR_items, DFA_transitions, terminal_symbols, nonterminal_symbols, production_order, start_nonterminal_symbol):
        actions = dict() #actions[state, terminal_symbol] = shift(a) / reduce(A -> a) / accept
        new_state = dict()  #new_state[state, nonterminal_symbol] = end_state
        start_item = tuple(["<#S>", tuple([start_nonterminal_symbol]), tuple(), tuple(["EMPTY"])])
        #print(start_item)
        #print(start_item)

        #First we build new_state table, because it is easier, and then actions table
        #Reminder: state -1 is void state, invalid
        for DFA_transition in DFA_transitions:
            if DFA_transition[1] in nonterminal_symbols and DFA_transitions[DFA_transition] != -1:
                new_state[DFA_transition] = DFA_transitions[DFA_transition]

        #for state in states:
        #    print(state, " -> ", states_LR_items[state])

        #print()
        #for transition in new_state:
        #    print(transition, " = stavi(", new_state[transition], ")")

        #While building actions table, for each state we first find terminal symbols for SHIFT operation
        #After that, we are looking for terminal symbols for REDUCE operation (since SHIFT has priority)
        #print(production_order)
        #print(DFA_transitions)
        for state in states:
            terminal_shift = set()
            terminal_reduce = set()

            if start_item in states_LR_items[state]:
                actions[state, "EMPTY"] = "ACCEPT"

                for lr_item in states_LR_items[state]:
                    if len(lr_item[2]) > 0 and DFA_transitions[(state, lr_item[2][0])] != -1 and lr_item[2][0] in terminal_symbols:
                        terminal_shift.add(copy.deepcopy(lr_item[2][0]))
                        actions[copy.deepcopy(state), copy.deepcopy(lr_item[2][0])] = tuple(["SHIFT"] + [copy.deepcopy(DFA_transitions[(state, lr_item[2][0])])])
                        #print("ACTION", state, lr_item[2][0])


            else:
                for lr_item in states_LR_items[state]:
                    if len(lr_item[2]) > 0 and DFA_transitions[(state, lr_item[2][0])] != -1 and lr_item[2][0] in terminal_symbols:
                        terminal_shift.add(copy.deepcopy(lr_item[2][0]))
                        actions[copy.deepcopy(state), copy.deepcopy(lr_item[2][0])] = tuple(["SHIFT"] + [copy.deepcopy(DFA_transitions[(state, lr_item[2][0])])])
                        #print("ACTION", state, lr_item[2][0])
                    
                        
                #print(state, terminal_shift)
                for lr_item in states_LR_items[state]:
                    if len(lr_item[2]) == 0:
                        current_production = Automaton.mergeCompleteProduction(copy.deepcopy(lr_item))
                        production_index = production_order[copy.deepcopy(current_production)]
                        #print(lr_item[3])

                        for current_terminal in lr_item[3]:
                            if current_terminal not in terminal_shift and current_terminal not in terminal_reduce:
                                is_highest_priority = True

                                for item_to_compare in states_LR_items[state]:
                                    if len(item_to_compare[2]) == 0:
                                        production_to_compare = Automaton.mergeCompleteProduction(copy.deepcopy(item_to_compare))
                                        index_to_compare = production_order[production_to_compare]
                                        #print(item_to_compare, production_to_compare, index_to_compare)
                                        if current_terminal in item_to_compare[3] and index_to_compare < production_index:
                                            is_highest_priority = False
                                            break
                                            
                                if is_highest_priority == True:
                                    terminal_reduce.add(copy.deepcopy(current_terminal))
                                    actions[state, copy.deepcopy(current_terminal)] = tuple(["REDUCE"] + [copy.deepcopy(current_production)])
                        
        #print(actions)
        return actions, new_state
            

def main():
    start_nonterminal_symbol = str()
    nonterminal_symbols = set()
    terminal_symbols = set()
    synchronized_tokens = set()
    productions = dict()    #production[left_side] = {(right_side_elements_1), (right_side_elements_2) ...}

    production_order = dict() #production[left_side, right_side] = n

    for line in sys.stdin:
        if line[0:2] == "%V":
            start_nonterminal_symbol = line.split()[1]
            nonterminal_symbols.update(line.split()[1:])
            
        elif line[0:2] == "%T":
            terminal_symbols.update(line.split()[1:])

        elif line[0:4] == "%Syn":
            synchronized_tokens.update(line.split()[1:])
            break


    current_left_side = ""
    n = 0
    while True:
        try:
            line = input()

        except EOFError:
            break

        
        if line[0] == ' ':
            right_side = tuple(line.strip().split())
            if current_left_side in productions:
                productions[current_left_side].add(right_side)

            else:
                productions[current_left_side] = set()
                productions[current_left_side].add(right_side)


            production_order[tuple([current_left_side]) + right_side] = n 
            n = n + 1

        else:
            current_left_side = line

    #rint(start_nonterminal_symbol, nonterminal_symbols, terminal_symbols, productions)
    LR_items_starts, transitions_starts = Automaton.grammarToEpsilonNFA(start_nonterminal_symbol, nonterminal_symbols, terminal_symbols, productions)

    #print(len(LR_items_starts))

    #suma = 0
    #for item in transitions_starts:
    #    suma = suma + len(transitions_starts[item])

    #print(suma)

    #print(LR_items_starts)
    states, states_LR_items, DFA_transitions = Automaton.epsilonNFAToDFA(LR_items_starts, transitions_starts, nonterminal_symbols, terminal_symbols)
    actions, new_state = Automaton.DFAToLRParser(states, states_LR_items, DFA_transitions, terminal_symbols, nonterminal_symbols, production_order, start_nonterminal_symbol)
    #print(len(states))
    #suma = 0

    #for transition in DFA_transitions:
    #    if DFA_transitions[transition] != -1:
    #        suma = suma + 1

    #print(suma)

    #for action in actions:
    #    if action[0] == 8:
    #        print(action, actions[action])

    #print(LR_items)
    #for state in states:
    #    print(state, states_LR_items[state])
    #
    #    for lr_item in states_LR_items[state]:
    #        print(" ", lr_item, " ", LR_items_starts[lr_item])
    #
    #    for transition in DFA_transitions:
    #        if transition[0] == state:
    #            print(transition, " -> ", DFA_transitions[transition])
    #
    #    print("------------")
        
    with open("analizator/table.txt", "w") as table_file:
        table_file.write("%new_state\n")
        for state in new_state:
            line = str(state[0]) + " " + str(state[1]) + " " + str(new_state[state]) + "\n"
            table_file.write(line)

        table_file.write("%actions\n")
        for action in actions:
            if actions[action] == "ACCEPT":
                line = str(action[0]) + " " + str(action[1]) + " " + str(actions[action]) + "\n"
                table_file.write(line)

            elif "SHIFT" in actions[action]:
                line = str(action[0]) + " " + str(action[1]) + " " + str(actions[action][0]) + " " + str(actions[action][1]) + "\n"
                table_file.write(line)
                
            else:
                line = str(action[0]) + " " + str(action[1]) + " " + str(actions[action][0])
                #print(actions[action][0])
                for argument in actions[action][1:]:
                    for symbol in argument:
                        line = line + " " + str(symbol)
                line = line + "\n"
                table_file.write(line)

        table_file.write("%Syn")
        for token in synchronized_tokens:
            line = " " + str(token)
            table_file.write(line)
            

                  
if __name__ == "__main__":
    main()
