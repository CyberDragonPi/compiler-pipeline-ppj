import sys
from tree import *
from SimpleExpressions import *
from AssemblyGenerator import *

def main():
    ScopeTreeNode.global_scope = ScopeTreeNode()
    root = None
    current_node = None
    current_indent = 0

    for line in sys.stdin:
        line_indent = len(line) - len(line.lstrip(" "))
        line = line.strip()
        
        if line_indent < current_indent:
            # move upwards
            for i in range(current_indent - line_indent):
                current_node = current_node.parent
        
        current_indent = line_indent

        if line[0] == '<':
            # variable
            v_name = line.strip("<>")

            if root == None:
                root = SynTreeNode(Symbol(False, v_name, None))
                root.scope = ScopeTreeNode.global_scope
                current_node = root
                continue
            
            new_node = SynTreeNode(Symbol(False, v_name, None), current_node)
            current_node.children.append(new_node)
            current_node = new_node

        else:
            # terminal symbol (lexeme)
            t_name, t_line, t_value = (("$", "-1", "") if line == "$" else line.split(" ", 2))

            new_node = SynTreeNode(Symbol(True, t_name, {"line": t_line, "str": t_value}), current_node)
            current_node.children.append(new_node)

    with open("a.frisc", "w") as frisc_code:
        frisc_code.write("        MOVE 40000, R7\n") #Part that initializes stack pointer
        frisc_code.write("        CALL F_MAIN\n")   #And calls main function
        frisc_code.write("        HALT\n\n")
        assembly_generator = AssemblyGenerator(frisc_code)

        SynTreeNode.set_asm_gen(assembly_generator)
        root.check()  #Writing the body of our code

        # this shouldn't happen here
        if not ScopeTreeNode.main_exists():
            print("main")
        elif not ScopeTreeNode.defs_exist():
            print("funkcija")

        assembly_generator.write_big_numbers() #Writing big numbers in code

        SimpleExpressions.write_add_func(frisc_code) #Writing the body of functions for simple expressions
        SimpleExpressions.write_subtract_func(frisc_code)
        SimpleExpressions.write_multiply_func(frisc_code)
        SimpleExpressions.write_divide_func(frisc_code)
        SimpleExpressions.write_modulo_func(frisc_code)

if __name__ == "__main__":
    main()