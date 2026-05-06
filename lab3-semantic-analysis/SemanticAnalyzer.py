import sys
from tree import *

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

    root.check()

    if not ScopeTreeNode.main_exists():
        print("main")
    elif not ScopeTreeNode.defs_exist():
        print("funkcija")

if __name__ == "__main__":
    main()