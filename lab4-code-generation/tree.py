from dataclasses import dataclass
from typing import Any
from AssemblyGenerator import AssemblyGenerator

@dataclass
class Symbol:
    is_terminal: bool
    name: str
    value: {str: str}

@dataclass
class DataType:
    type: str
    is_const: bool = False
    is_array: bool = False
    element_count: int = 0
    id: int = 0

    def is_implicitly_castable(self, other):
        return self.type == other.type and not self.is_array and not other.is_array or \
               self.type == "char" and other.type == "int" and not self.is_array and not other.is_array or \
               self.is_array and other.is_array and not self.is_const and other.is_const and self.type == other.type or \
               self.type == other.type and self.is_array == other.is_array and self.is_const == other.is_const

    def is_explicitly_castable(self, other):
        return self.is_implicitly_castable(other) or \
               self.type == "int" and other.type == "char" and not self.is_array and not other.is_array

@dataclass
class FunctionType:
    return_type: DataType
    param_types: [DataType]

@dataclass
class Function:
    type: FunctionType
    definition: "SynTreeNode" = None

class ScopeTreeNode:
    # examples:
    #   declarations["letter"] = DataType("char")
    #   declarations["numbers"] = DataType("int", is_array=True, element_count=4)
    #
    #   declarations["main"] = Function(FunctionType(DataType("int"), []), None)

    global_scope: "ScopeTreeNode"

    @staticmethod
    def main_exists():
        return ScopeTreeNode.global_scope.is_defined_func("main") and \
               ScopeTreeNode.global_scope.get("main").type == FunctionType(DataType("int"), [])

    @staticmethod
    def defs_exist():
        return ScopeTreeNode._defs(ScopeTreeNode.global_scope)
    
    @staticmethod
    def _defs(node):
        for name, decl in node.declarations.items():
            if not isinstance(decl, Function):
                continue

            if not (ScopeTreeNode.global_scope.is_defined_func(name) and \
               ScopeTreeNode.global_scope.get(name).type == decl.type):
                return False
        
        for child in node.children:
            if not ScopeTreeNode._defs(child):
                return False

        return True

    def __init__(self, parent=None):
        self.parent = parent
        self.children = []
        self.declarations = {}

        if self.parent != None:
            self.parent.children.append(self)

    def is_declared(self, name):
        current_scope = self
        while current_scope != None:
            if current_scope.is_declared_locally(name):
                return True
            
            current_scope = current_scope.parent

        return False
    
    def is_declared_locally(self, name):
        return name in self.declarations.keys()
    
    def get(self, name):
        current_scope = self
        while current_scope != None:
            if name in current_scope.declarations.keys():
                return current_scope.declarations[name]
            
            current_scope = current_scope.parent

        return False
    
    def is_defined_func(self, name):
        return self.is_declared(name) and self.get(name).definition != None

class SynTreeNode:
    asm_gen: AssemblyGenerator

    eval_mode: bool = False

    def __init__(self, symbol, parent=None):
        self.symbol = symbol
        self.parent = parent
        self.children = []
        self.attributes = {}
        if self.parent != None:
            self.scope = parent.scope

    def debug(self):
        self.__debug(0)

    def __debug(self, spaces):
        print(" " * spaces, end="")
        print(f"{self.symbol.name} {self.symbol.value if self.symbol.value != None else ''}")
        
        for child in self.children:
            child.__debug(spaces + 1)

    def print_production(self):
        print(f"<{self.symbol.name}> ::= ", end="")
        for child in self.children:
            if child.symbol.is_terminal:
                print(f"{child.symbol.name}({child.symbol.value['line']},{child.symbol.value['str']}) ", end="")
            else:
                print(f"<{child.symbol.name}> ", end="")
        
        print()

    def error(self):
        self.print_production()
        exit(0)

    @staticmethod
    def set_asm_gen(gen):
        SynTreeNode.asm_gen = gen

    def char_to_ascii(self, literal):
        if len(literal) == 3:
            return ord(literal[1])

        if literal == "'\\t'":
            return ord('\t')
        elif literal == "'\\n'":
            return ord('\n')
        elif literal == "'\\0'":
            return ord('\0')
        elif literal == "'\\''":
            return ord('\'')
        elif literal == "'\\\"'":
            return ord('\"')
        elif literal == "'\\\\'":
            return ord('\\')
        else:
            return 255
    
    ########################################
    #                                      #
    #          checking function           #
    #                                      #
    ########################################

    def check(self, attrs=None):
        if self.symbol.is_terminal:
            # this part should be simple
            return {}

        # propagate scope references
        for child in self.children:
            child.scope = self.scope        

        #Here are processed all possible nonterminals for expressions
        if self.symbol.name == "primarni_izraz": #This needs additional check for terminal symbols and their constraints
            if self.children[0].symbol.name == "IDN":
                identifier = self.children[0].symbol.value["str"]
                if not self.scope.is_declared(identifier):
                    self.error()

                dtype = self.scope.get(identifier)
                if isinstance(dtype, Function):
                    dtype = dtype.type

                self.attributes["type"] = dtype
                self.attributes["l_expression"] = isinstance(dtype, DataType) and not dtype.is_const and not dtype.is_array
                self.attributes["identifier"] = identifier

                # code generation
                if isinstance(dtype, FunctionType):
                    pass
                elif isinstance(dtype, DataType):
                    if dtype.is_array:
                        offset = SynTreeNode.asm_gen.get_offset(identifier, dtype.id)
                        if offset != None:
                            SynTreeNode.asm_gen.move("R5", "R0")
                            SynTreeNode.asm_gen.add_imm("R0", SynTreeNode.asm_gen.get_offset(identifier, dtype.id), "R0")
                            SynTreeNode.asm_gen.push("R0")
                        else:
                            SynTreeNode.asm_gen.push("R0")
                            pass
                    else:
                        SynTreeNode.asm_gen.load("R0", identifier, dtype.id)
                        SynTreeNode.asm_gen.push("R0")

            elif self.children[0].symbol.name  == "BROJ":
                value = self.children[0].symbol.value["str"]
                try:
                    value = int(value)
                except ValueError:
                    self.error()

                if value < -2147483648 or value > 2147483647:
                    self.error()

                self.attributes["type"] = DataType("int")
                self.attributes["l_expression"] = 0

                # code generation
                if SynTreeNode.eval_mode:
                    self.attributes["eval_value"] = value

                else:
                    SynTreeNode.asm_gen.move_imm("R0", value)
                    SynTreeNode.asm_gen.push("R0")

            elif self.children[0].symbol.name  == "ZNAK":
                literal = self.children[0].symbol.value["str"]
                if len(literal) > 3 and not literal in ["'\\t'", "'\\n'", "'\\0'", "'\\''", "'\\\"'", "'\\\\'"]:
                    self.error()

                self.attributes["type"] = DataType("char")
                self.attributes["l_expression"] = 0

                # code generation
                if SynTreeNode.eval_mode:
                    self.attributes["eval_value"] = self.char_to_ascii(literal)
                    
                else:
                    SynTreeNode.asm_gen.move_imm("R0", self.char_to_ascii(literal))
                    SynTreeNode.asm_gen.push("R0")

            elif self.children[0].symbol.name  == "NIZ_ZNAKOVA":
                literal = self.children[0].symbol.value["str"]
                escaped = False
                element_count = 0
                for ch in literal[1:-1]:
                    if escaped:
                        if ch not in ["t", "n", "0", "'", "\"", "\\"]:
                            self.error()
                        escaped = False
                        element_count += 1
                    else:
                        if ch == '\\':
                            escaped = True
                        else:
                            element_count += 1

                self.attributes["type"] = DataType("char", True, True, element_count)
                self.attributes["element_count"] = element_count
                self.attributes["l_expression"] = 0

            elif self.children[0].symbol.name  == "L_ZAGRADA" and self.children[1].symbol.name  == "izraz" and self.children[2].symbol.name  == "D_ZAGRADA":
                self.attributes = self.children[1].check() #returns type, l_expression and valid

                if self.attributes["valid"] == False:
                    self.error()

            else:   #This should never happen
                self.attributes["valid"] = False
                self.error()
            
            self.attributes["valid"] = True
            return self.attributes

        if self.symbol.name == "postfiks_izraz":
            self.attributes["is_array"] = False

            if self.children[0].symbol.name  == "primarni_izraz":
                child_attributes = self.children[0].check()

                self.attributes["type"] = child_attributes["type"]
                self.attributes["l_expression"] = child_attributes["l_expression"]
                
                if "identifier" in child_attributes.keys():
                    self.attributes["identifier"] = child_attributes["identifier"]

                # code generation
                if SynTreeNode.eval_mode:
                    self.attributes["eval_value"] = child_attributes["eval_value"]

                if child_attributes["valid"] == False:
                    self.attributes["valid"] = False
                    self.error()

            elif len(self.children) == 4 and self.children[0].symbol.name == "postfiks_izraz" and self.children[1].symbol.name == "L_UGL_ZAGRADA" and self.children[2].symbol.name == "izraz" and self.children[3].symbol.name == "D_UGL_ZAGRADA":
                child_attributes = self.children[0].check()
                if not isinstance(child_attributes["type"], DataType) or not child_attributes["type"].is_array:
                    self.error()

                SynTreeNode.asm_gen.pop("R0")

                index_expr_attributes = self.children[2].check()   # this evaluates the index expr and leaves the index on top of the stack
                if not isinstance(index_expr_attributes["type"], DataType) or not index_expr_attributes["type"].is_implicitly_castable(DataType("int")):
                    self.error()
                
                self.attributes["type"] = DataType(child_attributes["type"].type, False, child_attributes["type"].is_const)
                self.attributes["l_expression"] = not self.attributes["type"].is_const

                self.attributes["is_array"] = True

                # code generation
                identifier = child_attributes["identifier"]
                self.attributes["identifier"] = identifier

                SynTreeNode.asm_gen.pop("R2")   # put array index into R2
                SynTreeNode.asm_gen.load_array_element("R0", identifier, self.scope.get(identifier).id)
                SynTreeNode.asm_gen.push("R0")

            elif len(self.children) == 3 and self.children[0].symbol.name == "postfiks_izraz" and self.children[1].symbol.name == "L_ZAGRADA" and self.children[2].symbol.name == "D_ZAGRADA":
                child_attributes = self.children[0].check()
                if not (isinstance(child_attributes["type"], FunctionType) and len(child_attributes["type"].param_types) == 0):
                    self.error() 
                
                self.attributes["type"] = child_attributes["type"].return_type
                self.attributes["l_expression"] = 0

                # code generation
                SynTreeNode.asm_gen.call_func(child_attributes["identifier"])
                SynTreeNode.asm_gen.push("R6")

            elif len(self.children) == 4 and self.children[0].symbol.name == "postfiks_izraz" and self.children[1].symbol.name == "L_ZAGRADA" and self.children[2].symbol.name == "lista_argumenata" and self.children[3].symbol.name == "D_ZAGRADA":
                post_expr_attributes = self.children[0].check()
                arg_list_attributes = self.children[2].check()
                if not isinstance(post_expr_attributes["type"], FunctionType):
                    self.error()

                if len(post_expr_attributes["type"].param_types) != len(arg_list_attributes["types"]):
                    self.error()

                for i in range(len(post_expr_attributes["type"].param_types)):
                    if not arg_list_attributes["types"][i].is_implicitly_castable(post_expr_attributes["type"].param_types[i]):
                        self.error()

                self.attributes["type"] = post_expr_attributes["type"].return_type
                self.attributes["l_expression"] = 0

                # code generation
                SynTreeNode.asm_gen.call_func(post_expr_attributes["identifier"])
                SynTreeNode.asm_gen.call_cleanup(sum([4 for t in post_expr_attributes["type"].param_types]))
                SynTreeNode.asm_gen.push("R6")

            elif self.children[0].symbol.name == "postfiks_izraz" and self.children[1].symbol.name in ["OP_INC", "OP_DEC"]:
                child_attributes = self.children[0].check()

                if child_attributes["l_expression"] == 0 or not child_attributes["type"].is_implicitly_castable(DataType("int")):
                    self.error()
                
                self.attributes["type"] = DataType("int")
                self.attributes["l_expression"] = 0

                # code generation
                SynTreeNode.asm_gen.pop("R0")
                SynTreeNode.asm_gen.push("R0")

                if self.children[1].symbol.name == "OP_INC":
                    SynTreeNode.asm_gen.add_imm("R0", 1, "R0")

                elif self.children[1].symbol.name == "OP_DEC":
                    SynTreeNode.asm_gen.sub_imm("R0", 1, "R0")

                else:
                    print("I shouldn't be here (invalid postf operator)")
                
                SynTreeNode.asm_gen.store("R0", child_attributes["identifier"], self.scope.get(child_attributes["identifier"]).id)

            else:   #Error, this should never happen
                self.attributes["valid"] = False
                self.error()

            self.attributes["valid"] = True
            return self.attributes

        if self.symbol.name == "lista_argumenata":
            if self.children[0].symbol.name  == "izraz_pridruzivanja":
                child_attributes = self.children[0].check()

                self.attributes["types"] = [child_attributes["type"]]
            
            elif self.children[0].symbol.name == "lista_argumenata" and self.children[1].symbol.name == "ZAREZ" and self.children[2].symbol.name == "izraz_pridruzivanja":
                child_attributes = self.children[0].check()
                types = child_attributes["types"]

                child_attributes = self.children[2].check()

                self.attributes["types"] = types + [child_attributes["type"]]
            
            else:   #Error, should never happen
                self.attributes["valid"] = False
                self.error()

            self.attributes["valid"] = True
            return self.attributes

        if self.symbol.name == "unarni_izraz":
            if self.children[0].symbol.name == "postfiks_izraz":
                child_attributes = self.children[0].check()
                self.attributes["type"] = child_attributes["type"]
                self.attributes["l_expression"] = child_attributes["l_expression"]
                
                if "identifier" in child_attributes.keys():
                    self.attributes["identifier"] = child_attributes["identifier"]

                # code generation
                if SynTreeNode.eval_mode:
                    self.attributes["eval_value"] = child_attributes["eval_value"]

            elif (self.children[0].symbol.name in ["OP_INC", "OP_DEC"]) and self.children[1].symbol.name == "unarni_izraz":
                self.attributes["type"] = DataType("int")
                self.attributes["l_expression"] = 0

                child_attributes = self.children[1].check()

                if not isinstance(child_attributes["type"], DataType):
                    self.error()

                if child_attributes["l_expression"] == 0 or not child_attributes["type"].is_implicitly_castable(DataType("int")):
                    self.error()

                # code generation
                SynTreeNode.asm_gen.pop("R0")

                if self.children[0].symbol.name == "OP_INC":
                    SynTreeNode.asm_gen.add_imm("R0", 1, "R0")

                elif self.children[0].symbol.name == "OP_DEC":
                    SynTreeNode.asm_gen.sub_imm("R0", 1, "R0")

                else:
                    print("I shouldn't be here (invalid pref operator)")
                
                SynTreeNode.asm_gen.push("R0")
                SynTreeNode.asm_gen.store("R0", child_attributes["identifier"], self.scope.get(child_attributes["identifier"]).id)
            
            elif self.children[0].symbol.name == "unarni_operator" and self.children[1].symbol.name == "cast_izraz":
                self.attributes["type"] = DataType("int")
                self.attributes["l_expression"] = 0

                child_attributes = self.children[1].check()

                if not isinstance(child_attributes["type"], DataType):
                    self.error()

                if not child_attributes["type"].is_implicitly_castable(DataType("int")):
                    self.error()

                # code generation
                if self.children[0].children[0].symbol.name == "PLUS":
                    if SynTreeNode.eval_mode:
                        self.attributes["eval_value"] = self.children[1].attributes["eval_value"]

                elif self.children[0].children[0].symbol.name == "MINUS":
                    if SynTreeNode.eval_mode:
                        self.attributes["eval_value"] = -self.children[1].attributes["eval_value"]
                    else:
                        SynTreeNode.asm_gen.move_imm("R1", 0)
                        SynTreeNode.asm_gen.pop("R0")
                        SynTreeNode.asm_gen.sub("R1", "R0", "R0")
                        SynTreeNode.asm_gen.push("R0")

                elif self.children[0].children[0].symbol.name == "OP_TILDA":
                    if SynTreeNode.eval_mode:
                        self.attributes["eval_value"] = ~self.children[1].attributes["eval_value"]
                    else:
                        SynTreeNode.asm_gen.move_imm("R1", -1)
                        SynTreeNode.asm_gen.pop("R0")
                        SynTreeNode.asm_gen.sub("R1", "R0", "R0")
                        SynTreeNode.asm_gen.push("R0")
                
                elif self.children[0].children[0].symbol.name == "OP_NEG":
                    if SynTreeNode.eval_mode:
                        self.attributes["eval_value"] = (self.children[1].attributes["eval_value"] == 0)
                    else:
                        # todo: i have no idea how to do this
                        pass
                    

            else:   #Error, should never happen
                self.attributes["valid"] = False
                self.error()

            self.attributes["valid"] = True
            return self.attributes
       
        if self.symbol.name == "unarni_operator":
            if self.children[0].symbol.name in ["PLUS", "MINUS", "OP_TILDA", "OP_NEG"]:
                self.attributes = self.children[0].check()

            else:   #Error, should never happen
                self.attributes["valid"] = False
                self.error()

            self.attributes["valid"] = True
            return self.attributes

        if self.symbol.name == "cast_izraz":
            if self.children[0].symbol.name == "unarni_izraz":
                child_attributes = self.children[0].check()

                self.attributes["type"] = child_attributes["type"]
                self.attributes["l_expression"] = child_attributes["l_expression"]
            
                # code generation
                if SynTreeNode.eval_mode:
                    self.attributes["eval_value"] = child_attributes["eval_value"]

            elif self.children[0].symbol.name == "L_ZAGRADA" and self.children[1].symbol.name == "ime_tipa" and self.children[2].symbol.name == "D_ZAGRADA" and self.children[3].symbol.name == "cast_izraz":
                cast_type_attributes = self.children[1].check()
                expr_attributes = self.children[3].check()

                if not isinstance(expr_attributes["type"], DataType) or expr_attributes["type"].is_array:
                    self.error()

                if not expr_attributes["type"].is_explicitly_castable(cast_type_attributes["type"]):
                    self.error()

                self.attributes["type"] = cast_type_attributes["type"]
                self.attributes["l_expression"] = 0

                # code generation
                if SynTreeNode.eval_mode:
                    self.attributes["eval_value"] = child_attributes["eval_value"]

            else:   #Error, should never happen
                self.attributes["valid"] = False
                self.error()
            
            self.attributes["valid"] = True
            return self.attributes
                
        if self.symbol.name == "ime_tipa":
            if self.children[0].symbol.name == "specifikator_tipa":
                child_attributes = self.children[0].check()
                self.attributes["type"] = child_attributes["type"]

            elif self.children[0].symbol.name == "KR_CONST" and self.children[1].symbol.name == "specifikator_tipa":
                child_attributes = self.children[1].check()
                self.attributes["type"] = DataType(child_attributes["type"].type, True, child_attributes["type"].is_array)

                if not isinstance(child_attributes["type"], DataType):
                    self.error()

                if child_attributes["type"].type == "void":
                    self.error()

            else: #Error, should never happen
                self.attributes["valid"] = False
                self.error()

            self.attributes["valid"] = True
            return self.attributes
        
        if self.symbol.name == "specifikator_tipa":
            if self.children[0].symbol.name == "KR_VOID":
                self.attributes["type"] = DataType("void")
            
            elif self.children[0].symbol.name == "KR_CHAR":
                self.attributes["type"] = DataType("char")

            elif self.children[0].symbol.name == "KR_INT":
                self.attributes["type"] = DataType("int")

            else: #Error, should never happen
                self.attributes["valid"] = False
                self.error()

            self.attributes["valid"] = True
            return self.attributes

        if self.symbol.name == "multiplikativni_izraz":
            if self.children[0].symbol.name == "cast_izraz":
                child_attributes = self.children[0].check()
                self.attributes["type"] = child_attributes["type"]
                self.attributes["l_expression"] = child_attributes["l_expression"]

                # code generation
                if SynTreeNode.eval_mode:
                    self.attributes["eval_value"] = child_attributes["eval_value"]

            elif self.children[0].symbol.name == "multiplikativni_izraz" and self.children[1].symbol.name in ["OP_PUTA", "OP_DIJELI", "OP_MOD"] and self.children[2].symbol.name == "cast_izraz":
                self.attributes["type"] = DataType("int")
                self.attributes["l_expression"] = 0

                child_attributes = self.children[0].check()
                if not "type" in child_attributes.keys() or not isinstance(child_attributes["type"], DataType):
                    self.error()

                if not child_attributes["type"].is_implicitly_castable(DataType("int")):
                    self.error()

                child_attributes = self.children[2].check()
                if not "type" in child_attributes.keys() or not isinstance(child_attributes["type"], DataType):
                    self.error()

                if not child_attributes["type"].is_implicitly_castable(DataType("int")):
                    self.error()

                # code generation
                if self.children[1].symbol.name == "OP_PUTA":
                    if SynTreeNode.eval_mode:
                        self.attributes["eval_value"] = self.children[0].attributes["eval_value"] * self.children[2].attributes["eval_value"]
                    else:
                        # operands are already on the stack
                        SynTreeNode.asm_gen.call_func("LAB_MUL")
                        SynTreeNode.asm_gen.call_cleanup(2 * 4)
                        SynTreeNode.asm_gen.push("R6")

                elif self.children[1].symbol.name == "OP_DIJELI":
                    if SynTreeNode.eval_mode:
                        self.attributes["eval_value"] = self.children[0].attributes["eval_value"] // self.children[2].attributes["eval_value"]
                    else:
                        # operands are already on the stack
                        SynTreeNode.asm_gen.call_func("LAB_DIV")
                        SynTreeNode.asm_gen.call_cleanup(2 * 4)
                        SynTreeNode.asm_gen.push("R6")

                elif self.children[1].symbol.name == "OP_MOD":
                    if SynTreeNode.eval_mode:
                        self.attributes["eval_value"] = self.children[0].attributes["eval_value"] % self.children[2].attributes["eval_value"]
                    else:
                        # operands are already on the stack
                        SynTreeNode.asm_gen.call_func("LAB_MOD")
                        SynTreeNode.asm_gen.call_cleanup(2 * 4)
                        SynTreeNode.asm_gen.push("R6")
                


            else: #Error, should never happen
                self.attributes["valid"] = False
                self.error()
            
            self.attributes["valid"] = True
            return self.attributes

        if self.symbol.name == "aditivni_izraz":
            if self.children[0].symbol.name == "multiplikativni_izraz":
                child_attributes = self.children[0].check()
                self.attributes["type"] = child_attributes["type"]
                self.attributes["l_expression"] = child_attributes["l_expression"]

                # code generation
                if SynTreeNode.eval_mode:
                    self.attributes["eval_value"] = child_attributes["eval_value"]

            elif self.children[0].symbol.name == "aditivni_izraz" and self.children[1].symbol.name in ["PLUS", "MINUS"] and self.children[2].symbol.name == "multiplikativni_izraz":
                self.attributes["type"] = DataType("int")
                self.attributes["l_expression"] = 0

                child_attributes = self.children[0].check()
                if not "type" in child_attributes.keys() or not isinstance(child_attributes["type"], DataType):
                    self.error()

                if not child_attributes["type"].is_implicitly_castable(DataType("int")):
                    self.error()

                child_attributes = self.children[2].check()
                if not "type" in child_attributes.keys() or not isinstance(child_attributes["type"], DataType):
                    self.error()

                if not child_attributes["type"].is_implicitly_castable(DataType("int")):
                    self.error()

                # code generation
                if self.children[1].symbol.name == "PLUS":
                    if SynTreeNode.eval_mode:
                        self.attributes["eval_value"] = self.children[0].attributes["eval_value"] + self.children[2].attributes["eval_value"]
                    else:
                        SynTreeNode.asm_gen.pop("R1")
                        SynTreeNode.asm_gen.pop("R0")
                        SynTreeNode.asm_gen.add("R0", "R1", "R0")
                        SynTreeNode.asm_gen.push("R0")

                elif self.children[1].symbol.name == "MINUS":
                    if SynTreeNode.eval_mode:
                        self.attributes["eval_value"] = self.children[0].attributes["eval_value"] - self.children[2].attributes["eval_value"]
                    else:
                        SynTreeNode.asm_gen.pop("R1")
                        SynTreeNode.asm_gen.pop("R0")
                        SynTreeNode.asm_gen.sub("R0", "R1", "R0")
                        SynTreeNode.asm_gen.push("R0")

            else:   #Error, this should never happen
                self.attributes["valid"] = False
                self.error()

            self.attributes["valid"] = True
            return self.attributes
        
        if self.symbol.name == "odnosni_izraz":
            if self.children[0].symbol.name == "aditivni_izraz":
                child_attributes = self.children[0].check()
                self.attributes["type"] = child_attributes["type"]
                self.attributes["l_expression"] = child_attributes["l_expression"]

                # code generation
                if SynTreeNode.eval_mode:
                    self.attributes["eval_value"] = child_attributes["eval_value"]

            elif self.children[0].symbol.name == "odnosni_izraz" and self.children[1].symbol.name in ["OP_LT", "OP_GT", "OP_LTE", "OP_GTE"] and self.children[2].symbol.name == "aditivni_izraz":
                self.attributes["type"] = DataType("int")
                self.attributes["l_expression"] = 0

                child_attributes = self.children[0].check()
                if not "type" in child_attributes.keys() or not isinstance(child_attributes["type"], DataType):
                    self.error()

                if not child_attributes["type"].is_implicitly_castable(DataType("int")):
                    self.error()

                child_attributes = self.children[2].check()
                if not "type" in child_attributes.keys() or not isinstance(child_attributes["type"], DataType):
                    self.error()

                if not child_attributes["type"].is_implicitly_castable(DataType("int")):
                    self.error()

                # code generation
                SynTreeNode.asm_gen.pop("R1")
                SynTreeNode.asm_gen.pop("R0")
                SynTreeNode.asm_gen.cmp("R0", "R1")

                id = SynTreeNode.asm_gen.if_start()

                if self.children[1].symbol.name == "OP_LT":
                    SynTreeNode.asm_gen.else_enter(id, "SGE")
                elif self.children[1].symbol.name == "OP_GT":
                    SynTreeNode.asm_gen.else_enter(id, "SLE")
                elif self.children[1].symbol.name == "OP_LTE":
                    SynTreeNode.asm_gen.else_enter(id, "SGT")
                elif self.children[1].symbol.name == "OP_GTE":
                    SynTreeNode.asm_gen.else_enter(id, "SLT")
                
                # condition satisfied
                SynTreeNode.asm_gen.move_imm("R0", 1)
                SynTreeNode.asm_gen.push("R0")
                SynTreeNode.asm_gen.if_skip(id)   # skip else

                SynTreeNode.asm_gen.else_start(id)

                # condition not satisfied
                SynTreeNode.asm_gen.move_imm("R0", 0)
                SynTreeNode.asm_gen.push("R0")
                
                SynTreeNode.asm_gen.if_end(id)


            else: #Error should never happen
                self.attributes["valid"] = False
                self.error()

            self.attributes["valid"] = True
            return self.attributes

        if self.symbol.name == "jednakosni_izraz":
            if self.children[0].symbol.name == "odnosni_izraz":
                child_attributes = self.children[0].check()

                self.attributes["type"] = child_attributes["type"]
                self.attributes["l_expression"] = child_attributes["l_expression"]

                # code generation
                if SynTreeNode.eval_mode:
                    self.attributes["eval_value"] = child_attributes["eval_value"]

            elif self.children[0].symbol.name == "jednakosni_izraz" and self.children[1].symbol.name in ["OP_EQ", "OP_NEQ"] and self.children[2].symbol.name == "odnosni_izraz":
                self.attributes["type"] = DataType("int")
                self.attributes["l_expression"] = 0

                child_attributes = self.children[0].check()
                if not "type" in child_attributes.keys() or not isinstance(child_attributes["type"], DataType) or not child_attributes["type"].is_implicitly_castable(DataType("int")):
                    self.error()

                child_attributes = self.children[2].check()
                if not "type" in child_attributes.keys() or not isinstance(child_attributes["type"], DataType) or not child_attributes["type"].is_implicitly_castable(DataType("int")):
                    self.error()

                # code generation
                SynTreeNode.asm_gen.pop("R1")
                SynTreeNode.asm_gen.pop("R0")
                SynTreeNode.asm_gen.cmp("R0", "R1")

                id = SynTreeNode.asm_gen.if_start()

                if self.children[1].symbol.name == "OP_EQ":
                    SynTreeNode.asm_gen.else_enter(id, "NE")
                elif self.children[1].symbol.name == "OP_NEQ":
                    SynTreeNode.asm_gen.else_enter(id, "EQ")
                
                # condition satisfied
                SynTreeNode.asm_gen.move_imm("R0", 1)
                SynTreeNode.asm_gen.push("R0")
                SynTreeNode.asm_gen.if_skip(id)   # skip else

                SynTreeNode.asm_gen.else_start(id)

                # condition not satisfied
                SynTreeNode.asm_gen.move_imm("R0", 0)
                SynTreeNode.asm_gen.push("R0")
                
                SynTreeNode.asm_gen.if_end(id)

            else:   #Error, should never happen
                self.attributes["valid"] = False
                self.error()

            self.attributes["valid"] = True
            return self.attributes

        if self.symbol.name == "bin_i_izraz":
            if self.children[0].symbol.name == "jednakosni_izraz":
                child_attributes = self.children[0].check()
                self.attributes["type"] = child_attributes["type"]
                self.attributes["l_expression"] = child_attributes["l_expression"]

                # code generation
                if SynTreeNode.eval_mode:
                    self.attributes["eval_value"] = child_attributes["eval_value"]

            elif self.children[0].symbol.name == "bin_i_izraz" and self.children[1].symbol.name == "OP_BIN_I" and self.children[2].symbol.name == "jednakosni_izraz":
                self.attributes["type"] = DataType("int")
                self.attributes["l_expression"] = 0

                child_attributes = self.children[0].check()
                if not "type" in child_attributes.keys() or not isinstance(child_attributes["type"], DataType):
                    self.error()

                if not child_attributes["type"].is_implicitly_castable(DataType("int")):
                    self.error()

                child_attributes = self.children[2].check()
                if not "type" in child_attributes.keys() or not isinstance(child_attributes["type"], DataType):
                    self.error()

                if not child_attributes["type"].is_implicitly_castable(DataType("int")):
                    self.error()

                # code generation
                if SynTreeNode.eval_mode:
                    self.attributes["eval_value"] = self.children[0].attributes["eval_value"] & self.children[2].attributes["eval_value"]
                else:
                    SynTreeNode.asm_gen.pop("R1")
                    SynTreeNode.asm_gen.pop("R0")
                    SynTreeNode.asm_gen.bitand("R0", "R1", "R0")
                    SynTreeNode.asm_gen.push("R0")

            else: #Error, should never happen
                self.attributes["valid"] = False
                self.error()

            self.attributes["valid"] = True
            return self.attributes

        if self.symbol.name == "bin_xili_izraz":
            if self.children[0].symbol.name == "bin_i_izraz":
                child_attributes = self.children[0].check()
                self.attributes["type"] = child_attributes["type"]
                self.attributes["l_expression"] = child_attributes["l_expression"]

                # code generation
                if SynTreeNode.eval_mode:
                    self.attributes["eval_value"] = child_attributes["eval_value"]

            elif self.children[0].symbol.name == "bin_xili_izraz" and self.children[1].symbol.name == "OP_BIN_XILI" and self.children[2].symbol.name == "bin_i_izraz":
                self.attributes["type"] = DataType("int")
                self.attributes["l_expression"] = 0

                child_attributes = self.children[0].check()
                if not "type" in child_attributes.keys() or not isinstance(child_attributes["type"], DataType):
                    self.error()

                if not child_attributes["type"].is_implicitly_castable(DataType("int")):
                    self.error()

                child_attributes = self.children[2].check()
                if not "type" in child_attributes.keys() or not isinstance(child_attributes["type"], DataType):
                    self.error()

                if not child_attributes["type"].is_implicitly_castable(DataType("int")):
                    self.error()

                # code generation
                if SynTreeNode.eval_mode:
                    self.attributes["eval_value"] = self.children[0].attributes["eval_value"] ^ self.children[2].attributes["eval_value"]
                else:
                    SynTreeNode.asm_gen.pop("R1")
                    SynTreeNode.asm_gen.pop("R0")
                    SynTreeNode.asm_gen.bitxor("R0", "R1", "R0")
                    SynTreeNode.asm_gen.push("R0")

            else:   #Error, should never happen
                self.attributes["valid"] = False
                self.error()

            self.attributes["valid"] = True
            return self.attributes

        if self.symbol.name == "bin_ili_izraz":
            if self.children[0].symbol.name == "bin_xili_izraz":
                child_attributes = self.children[0].check()
                self.attributes["type"] = child_attributes["type"]
                self.attributes["l_expression"] = child_attributes["l_expression"]

                # code generation
                if SynTreeNode.eval_mode:
                    self.attributes["eval_value"] = child_attributes["eval_value"]

            elif self.children[0].symbol.name == "bin_ili_izraz" and self.children[1].symbol.name == "OP_BIN_ILI" and self.children[2].symbol.name == "bin_xili_izraz":
                self.attributes["type"] = DataType("int")
                self.attributes["l_expression"] = 0

                child_attributes = self.children[0].check()
                if not "type" in child_attributes.keys() or not isinstance(child_attributes["type"], DataType):
                    self.error()

                if not child_attributes["type"].is_implicitly_castable(DataType("int")):
                    self.error()

                child_attributes = self.children[2].check()
                if not "type" in child_attributes.keys() or not isinstance(child_attributes["type"], DataType):
                    self.error()

                if not child_attributes["type"].is_implicitly_castable(DataType("int")):
                    self.error()

                # code generation
                if SynTreeNode.eval_mode:
                    self.attributes["eval_value"] = self.children[0].attributes["eval_value"] | self.children[2].attributes["eval_value"]
                else:
                    SynTreeNode.asm_gen.pop("R1")
                    SynTreeNode.asm_gen.pop("R0")
                    SynTreeNode.asm_gen.bitor("R0", "R1", "R0")
                    SynTreeNode.asm_gen.push("R0")

            else: #Error, should never happen
                self.attributes["valid"] = False
                self.error()

            self.attributes["valid"] = True
            return self.attributes

        if self.symbol.name == "log_i_izraz":
            if self.children[0].symbol.name == "bin_ili_izraz":
                child_attributes = self.children[0].check()
                self.attributes["type"] = child_attributes["type"]
                self.attributes["l_expression"] = child_attributes["l_expression"]

                # code generation
                if SynTreeNode.eval_mode:
                    self.attributes["eval_value"] = child_attributes["eval_value"]

            elif self.children[0].symbol.name == "log_i_izraz" and self.children[1].symbol.name == "OP_I" and self.children[2].symbol.name == "bin_ili_izraz":
                self.attributes["type"] = DataType("int")
                self.attributes["l_expression"] = 0

                child_attributes = self.children[0].check()
                if not "type" in child_attributes.keys() or not isinstance(child_attributes["type"], DataType):
                    self.error()

                if not child_attributes["type"].is_implicitly_castable(DataType("int")):
                    self.error()

                # code generation (check left hand side for short circuit)
                SynTreeNode.asm_gen.pop("R0")
                SynTreeNode.asm_gen.cmp_imm("R0", 0)

                id = SynTreeNode.asm_gen.if_start()
                SynTreeNode.asm_gen.else_enter(id, "NE")

                # left hand side is false
                SynTreeNode.asm_gen.move_imm("R0", 0)
                SynTreeNode.asm_gen.push("R0")
                SynTreeNode.asm_gen.if_skip(id)   # skip else

                SynTreeNode.asm_gen.else_start(id)

                child_attributes = self.children[2].check()
                if not "type" in child_attributes.keys() or not isinstance(child_attributes["type"], DataType):
                    self.error()

                if not child_attributes["type"].is_implicitly_castable(DataType("int")):
                    self.error()

                # no short circuit, rhs is evaluated and result is on top of the stack
                
                SynTreeNode.asm_gen.if_end(id)
                
            else: #Error, should never happen
                self.attributes["valid"] = False
                self.error()

            self.attributes["valid"] = True
            return self.attributes

        if self.symbol.name == "log_ili_izraz":
            if self.children[0].symbol.name == "log_i_izraz":
                child_attributes = self.children[0].check()
                self.attributes["type"] = child_attributes["type"]
                self.attributes["l_expression"] = child_attributes["l_expression"]

                # code generation
                if SynTreeNode.eval_mode:
                    self.attributes["eval_value"] = child_attributes["eval_value"]

            elif self.children[0].symbol.name == "log_ili_izraz" and self.children[1].symbol.name == "OP_ILI" and self.children[2].symbol.name == "log_i_izraz":
                self.attributes["type"] = DataType("int")
                self.attributes["l_expression"] = 0

                child_attributes = self.children[0].check()
                if not "type" in child_attributes.keys() or not isinstance(child_attributes["type"], DataType):
                    self.error()

                if not child_attributes["type"].is_implicitly_castable(DataType("int")):
                    self.error()

                # code generation (check left hand side for short circuit)
                SynTreeNode.asm_gen.pop("R0")
                SynTreeNode.asm_gen.cmp_imm("R0", 0)

                id = SynTreeNode.asm_gen.if_start()
                SynTreeNode.asm_gen.else_enter(id, "EQ")

                # left hand side is true
                SynTreeNode.asm_gen.move_imm("R0", 1)
                SynTreeNode.asm_gen.push("R0")
                SynTreeNode.asm_gen.if_skip(id)   # skip else

                SynTreeNode.asm_gen.else_start(id)

                child_attributes = self.children[2].check()
                if not "type" in child_attributes.keys() or not isinstance(child_attributes["type"], DataType):
                    self.error()

                if not child_attributes["type"].is_implicitly_castable(DataType("int")):
                    self.error()

                # no short circuit, rhs is evaluated and result is on top of the stack
                
                SynTreeNode.asm_gen.if_end(id)

            else: #Error, should never happen
                self.attributes["valid"] = False
                self.error()
            
            self.attributes["valid"] = True
            return self.attributes

        if self.symbol.name == "izraz_pridruzivanja":
            if self.children[0].symbol.name == "log_ili_izraz":
                child_attributes = self.children[0].check()
                self.attributes["type"] = child_attributes["type"]
                self.attributes["l_expression"] = child_attributes["l_expression"]

                # code generation
                if SynTreeNode.eval_mode:
                    self.attributes["eval_value"] = child_attributes["eval_value"]
            
            elif self.children[0].symbol.name == "postfiks_izraz" and self.children[1].symbol.name == "OP_PRIDRUZI" and self.children[2].symbol.name == "izraz_pridruzivanja":
                child_attributes = self.children[0].check()
                if child_attributes["l_expression"] == 0:
                    self.error()

                postfiks_izraz_type = child_attributes["type"]

                child_attributes = self.children[2].check()
                if not "type" in child_attributes.keys() or not isinstance(child_attributes["type"], DataType):
                    self.error()

                if not child_attributes["type"].is_implicitly_castable(postfiks_izraz_type):
                    self.error()

                self.attributes["type"] = postfiks_izraz_type
                self.attributes["l_expression"] = 0

                # code generation
                if self.children[0].attributes["is_array"]:
                    child_identifier = self.children[0].attributes["identifier"]

                    SynTreeNode.asm_gen.pop("R0")
                    SynTreeNode.asm_gen.store_array_element("R0", child_identifier, self.scope.get(child_identifier).id)
                    SynTreeNode.asm_gen.push("R0")

                else:
                    child_identifier = self.children[0].attributes["identifier"]

                    SynTreeNode.asm_gen.pop("R0")
                    SynTreeNode.asm_gen.store("R0", child_identifier, self.scope.get(child_identifier).id)
                    SynTreeNode.asm_gen.push("R0")

            else: #Error, should never happen
                self.attributes["valid"] = False
                self.error()

            self.attributes["valid"] = True
            return self.attributes

        if self.symbol.name == "izraz":
            if self.children[0].symbol.name == "izraz_pridruzivanja":
                child_attributes = self.children[0].check()

                self.attributes["type"] = child_attributes["type"]
                self.attributes["l_expression"] = child_attributes["l_expression"]

                # code generation
                if SynTreeNode.eval_mode:
                    self.attributes["eval_value"] = child_attributes["eval_value"]

            elif self.children[0].symbol.name == "izraz" and self.children[1].symbol.name == "ZAREZ" and self.children[2].symbol.name == "izraz_pridruzivanja":
                self.children[0].check()
                
                child_attributes = self.children[2].check()
                
                self.attributes["type"] = child_attributes["type"]
                self.attributes["l_expression"] = 0

            else: #Error, should never happen
                self.attributes["valid"] = False
                self.error()

            self.attributes["valid"] = True
            return self.attributes

        #Here are processed all possible nonterminals for commands
        if self.symbol.name == "slozena_naredba":
            self.scope = ScopeTreeNode(self.scope)
            for child in self.children:
                child.scope = self.scope

            if self.children[0].symbol.name == "L_VIT_ZAGRADA" and self.children[1].symbol.name == "lista_naredbi" and self.children[2].symbol.name == "D_VIT_ZAGRADA":
                self.children[1].check()

            elif self.children[0].symbol.name == "L_VIT_ZAGRADA" and self.children[1].symbol.name == "lista_deklaracija" and self.children[2].symbol.name == "lista_naredbi" and self.children[3].symbol.name == "D_VIT_ZAGRADA":
                self.children[1].check()
                self.children[2].check()

            else: #Error, should never happen
                self.attributes["valid"] = False
                self.error()
            
            self.attributes["valid"] = True
            return self.attributes

        if self.symbol.name == "lista_naredbi":
            if self.children[0].symbol.name == "naredba":
                self.children[0].check()

            elif self.children[0].symbol.name == "lista_naredbi" and self.children[1].symbol.name == "naredba":
                self.children[0].check()
                self.children[1].check()

            else: #Error, should never happen
                self.attributes["valid"] = False
                self.error()

            self.attributes["valid"] = True
            return self.attributes

        if self.symbol.name == "naredba":
            if self.children[0].symbol.name in ["slozena_naredba", "izraz_naredba", "naredba_grananja", "naredba_petlje", "naredba_skoka"]:
                self.children[0].check()

            else: #Error, this should never happen
                self.attributes["valid"] == False
                self.error()

            self.attributes["valid"] = True
            return self.attributes

        if self.symbol.name == "izraz_naredba":
            if self.children[0].symbol.name == "TOCKAZAREZ":
                self.attributes["type"] = DataType("int")

            elif self.children[0].symbol.name == "izraz" and self.children[1].symbol.name == "TOCKAZAREZ":
                child_attributes = self.children[0].check()
                self.attributes["type"] = child_attributes["type"]

            else: #Error, this should never happen
                self.attributes["valid"] == False
                self.error()

            self.attributes["valid"] = True
            return self.attributes
            
        if self.symbol.name == "naredba_grananja":
            if len(self.children) == 5 and self.children[0].symbol.name == "KR_IF" and self.children[1].symbol.name == "L_ZAGRADA" and self.children[2].symbol.name == "izraz" and self.children[3].symbol.name == "D_ZAGRADA" and self.children[4].symbol.name == "naredba":
                child_attributes = self.children[2].check()
                if not "type" in child_attributes.keys() or not isinstance(child_attributes["type"], DataType):
                    self.error()

                if not child_attributes["type"].is_implicitly_castable(DataType("int")):
                    self.error()

                # code generation
                SynTreeNode.asm_gen.pop("R0")
                SynTreeNode.asm_gen.cmp("R0", "0")

                id = SynTreeNode.asm_gen.if_start()

                SynTreeNode.asm_gen.if_skip(id, "EQ")
                
                # condition satisfied
                self.children[4].check()

                SynTreeNode.asm_gen.if_end(id)
            
            elif len(self.children) == 7 and self.children[0].symbol.name == "KR_IF" and self.children[1].symbol.name == "L_ZAGRADA" and self.children[2].symbol.name == "izraz" and self.children[3].symbol.name == "D_ZAGRADA" and self.children[4].symbol.name == "naredba" and self.children[5].symbol.name == "KR_ELSE" and self.children[6].symbol.name == "naredba":
                child_attributes = self.children[2].check()
                if not "type" in child_attributes.keys() or not isinstance(child_attributes["type"], DataType):
                    self.error()

                if not child_attributes["type"].is_implicitly_castable(DataType("int")):
                    self.error()
                
                # code generation
                SynTreeNode.asm_gen.pop("R0")
                SynTreeNode.asm_gen.cmp("R0", "0")

                id = SynTreeNode.asm_gen.if_start()

                SynTreeNode.asm_gen.else_enter(id, "EQ")
                
                # condition satisfied
                self.children[4].check()

                SynTreeNode.asm_gen.if_skip(id)   # skip else

                SynTreeNode.asm_gen.else_start(id)

                # condition not satisfied
                self.children[6].check()
                
                SynTreeNode.asm_gen.if_end(id)
                
            else: #Error, this should never happen
                self.attributes["valid"] == False
                self.error()

            self.attributes["valid"] = True
            return self.attributes

        if self.symbol.name == "naredba_petlje":
            if self.children[0].symbol.name == "KR_WHILE" and self.children[1].symbol.name == "L_ZAGRADA" and self.children[2].symbol.name == "izraz" and self.children[3].symbol.name == "D_ZAGRADA" and self.children[4].symbol.name == "naredba":
                # code generation: loop start label and remember loop id
                id = SynTreeNode.asm_gen.loop_start()
                
                child_attributes = self.children[2].check()
                if not "type" in child_attributes.keys() or not isinstance(child_attributes["type"], DataType):
                    self.error()

                if not child_attributes["type"].is_implicitly_castable(DataType("int")):
                    self.error()

                # code generation: check loop condition
                SynTreeNode.asm_gen.pop("R0")
                SynTreeNode.asm_gen.cmp_imm("R0", 0)
                SynTreeNode.asm_gen.loop_break(id, "EQ") 

                self.children[4].check()

                SynTreeNode.asm_gen.loop_continue(id)
                SynTreeNode.asm_gen.loop_end(id)

            elif self.children[0].symbol.name == "KR_FOR" and self.children[1].symbol.name == "L_ZAGRADA" and self.children[2].symbol.name == "izraz_naredba" and self.children[3].symbol.name == "izraz_naredba" and self.children[4].symbol.name == "D_ZAGRADA" and self.children[5].symbol.name == "naredba":
                self.children[2].check()

                # code generation: loop start label and remember loop id
                id = SynTreeNode.asm_gen.loop_start()

                child_attributes = self.children[3].check()   # this generates comparison code which leaves the comparison result at the top of the stack
                if not "type" in child_attributes.keys() or not isinstance(child_attributes["type"], DataType):
                    self.error()

                if not child_attributes["type"].is_implicitly_castable(DataType("int")):
                    self.error()

                # code generation: check loop condition
                SynTreeNode.asm_gen.pop("R0")
                SynTreeNode.asm_gen.cmp_imm("R0", 0)
                SynTreeNode.asm_gen.loop_break(id, "EQ") 

                self.children[5].check()

                SynTreeNode.asm_gen.loop_continue(id)
                SynTreeNode.asm_gen.loop_end(id)

            elif self.children[0].symbol.name == "KR_FOR" and self.children[1].symbol.name == "L_ZAGRADA" and self.children[2].symbol.name == "izraz_naredba" and self.children[3].symbol.name == "izraz_naredba" and self.children[4].symbol.name == "izraz" and self.children[5].symbol.name == "D_ZAGRADA" and self.children[6].symbol.name == "naredba":
                self.children[2].check()    # this will generate the (i = 0) code

                # code generation: loop start label and remember loop id
                id = SynTreeNode.asm_gen.loop_start()

                child_attributes = self.children[3].check()   # this generates comparison code which leaves the comparison result at the top of the stack
                if not "type" in child_attributes.keys() or not isinstance(child_attributes["type"], DataType) or not child_attributes["type"].is_implicitly_castable(DataType("int")):
                    self.error()

                # code generation: check loop condition
                SynTreeNode.asm_gen.pop("R0")
                SynTreeNode.asm_gen.cmp_imm("R0", 0)
                SynTreeNode.asm_gen.loop_break(id, "EQ") 

                self.children[6].check()    # this generates commands inside the loop

                self.children[4].check()    # this generates counter increment

                SynTreeNode.asm_gen.loop_continue(id)
                SynTreeNode.asm_gen.loop_end(id)

            else:   #Error, this should never happen
                self.attributes["valid"] = False
                self.error()

            self.attributes["valid"] = True
            return self.attributes

        if self.symbol.name == "naredba_skoka":
            if self.children[0].symbol.name in ["KR_CONTINUE", "KR_BREAK"] and self.children[1].symbol.name == "TOCKAZAREZ":
                parent_node = self.parent
                found = False
                while parent_node != None:
                    if parent_node.symbol.name == "naredba_petlje":
                        found = True
                        break
                    parent_node = parent_node.parent
                
                if not found:
                    # no enclosing loop found!
                    self.error()

            elif self.children[0].symbol.name == "KR_RETURN" and self.children[1].symbol.name == "TOCKAZAREZ":
                parent_node = self.parent
                found = False
                while parent_node != None:
                    if parent_node.symbol.name == "definicija_funkcije":
                        found = True
                        break
                    parent_node = parent_node.parent
                
                if not found or parent_node.children[0].attributes["type"] != DataType("void"):
                    # no enclosing function found!
                    self.error()

                # code generation
                SynTreeNode.function_return()

            elif self.children[0].symbol.name == "KR_RETURN" and self.children[1].symbol.name == "izraz" and self.children[2].symbol.name == "TOCKAZAREZ":
                child_attributes = self.children[1].check()

                parent_node = self.parent
                found = False
                while parent_node != None:
                    if parent_node.symbol.name == "definicija_funkcije":
                        found = True
                        break
                    parent_node = parent_node.parent

                if not "type" in child_attributes.keys() or not isinstance(child_attributes["type"], DataType):
                    self.error()
                
                if not found or not child_attributes["type"].is_implicitly_castable(parent_node.children[0].attributes["type"]):
                    # no enclosing function with correct return type found!
                    self.error()

                # code generation
                SynTreeNode.asm_gen.pop("R6")
                SynTreeNode.asm_gen.function_return()

            else:   #Error, should never happen
                self.attributes["valid"] = False
                self.error()

            self.attributes["valid"] = True
            return self.attributes    
        
        if self.symbol.name == "prijevodna_jedinica":
            for child in self.children:
                child.check()

            return self.attributes

        if self.symbol.name == "vanjska_deklaracija":
            if self.children[0].symbol.name == "deklaracija":
                SynTreeNode.eval_mode = True

            self.children[0].check()

            SynTreeNode.eval_mode = False

            return self.attributes

        
        #Here are processed all posssible nonterminals for declarations and definitions
        if self.symbol.name == "definicija_funkcije":
            if self.children[0].symbol.name == "ime_tipa" and self.children[1].symbol.name == "IDN" and self.children[2].symbol.name == "L_ZAGRADA" and \
               self.children[3].symbol.name == "KR_VOID" and self.children[4].symbol.name == "D_ZAGRADA" and self.children[5].symbol.name == "slozena_naredba":
                
                child_attributes = self.children[0].check()

                if not "type" in child_attributes.keys() or not isinstance(child_attributes["type"], DataType):
                    self.error()

                if child_attributes["type"].is_const:
                    self.error()
                
                identifier = self.children[1].symbol.value["str"]
                return_type = self.children[0].attributes["type"]
                param_types = []

                ftype = FunctionType(return_type, param_types)

                if ScopeTreeNode.global_scope.is_defined_func(identifier):
                    self.error()

                if ScopeTreeNode.global_scope.is_declared(identifier):
                    if not isinstance(ScopeTreeNode.global_scope.get(identifier), Function):
                        self.error()

                    if ScopeTreeNode.global_scope.get(identifier).type != ftype:
                        self.error()
                
                ScopeTreeNode.global_scope.declarations[identifier] = Function(ftype, self)

                # code generation
                SynTreeNode.asm_gen.function_start(identifier, [])

                self.children[5].check()

                if return_type.type == "void":
                    SynTreeNode.asm_gen.function_return()

                SynTreeNode.asm_gen.function_end()

            elif self.children[0].symbol.name == "ime_tipa" and self.children[1].symbol.name == "IDN" and self.children[2].symbol.name == "L_ZAGRADA" and \
                 self.children[3].symbol.name == "lista_parametara" and self.children[4].symbol.name == "D_ZAGRADA" and self.children[5].symbol.name == "slozena_naredba":
            
                child_attributes = self.children[0].check()

                if not "type" in child_attributes.keys() or not isinstance(child_attributes["type"], DataType):
                    self.error()

                if child_attributes["type"].is_const:
                    self.error()
                
                identifier = self.children[1].symbol.value["str"]
                return_type = self.children[0].attributes["type"]

                if ScopeTreeNode.global_scope.is_defined_func(identifier):
                    self.error()

                child_attributes = self.children[3].check()

                param_types = child_attributes["types"]
                param_names = child_attributes["names"]
                ftype = FunctionType(return_type, param_types)

                if ScopeTreeNode.global_scope.is_declared(identifier):
                    if not isinstance(ScopeTreeNode.global_scope.get(identifier), Function):
                        self.error()

                    if ScopeTreeNode.global_scope.get(identifier).type != ftype:
                        self.error()
                
                ScopeTreeNode.global_scope.declarations[identifier] = Function(ftype, self)

                self.children[5].scope = ScopeTreeNode(self.scope)
                for i in range(len(param_types)):
                    name = param_names[i]
                    type = param_types[i]

                    self.children[5].scope.declarations[name] = type

                # code generation
                ids = SynTreeNode.asm_gen.function_start(identifier, [(param_names[i], 4, param_types[i].is_array) for i in range(len(param_names))])

                for i in range(len(param_names)):
                    name = param_names[i]

                    self.children[5].scope.declarations[name].id = ids[i]

                self.children[5].check()

                if return_type.type == "void":
                    SynTreeNode.asm_gen.function_return()

                SynTreeNode.asm_gen.function_end()

            else:
                # I shouldn't be here!
                self.error()

            return self.attributes

        if self.symbol.name == "lista_parametara":
            if self.children[0].symbol.name == "deklaracija_parametra":
                child_attributes = self.children[0].check()
                
                self.attributes["types"] = [child_attributes["type"]]
                self.attributes["names"] = [child_attributes["name"]]
            
            elif self.children[0].symbol.name == "lista_parametara" and self.children[1].symbol.name == "ZAREZ" and \
                 self.children[2].symbol.name == "deklaracija_parametra":
                
                attr1 = self.children[0].check()
                attr2 = self.children[2].check()

                if attr2["name"] in attr1["names"]:
                    self.error()
                
                self.attributes["types"] = attr1["types"] + [attr2["type"]]
                self.attributes["names"] = attr1["names"] + [attr2["name"]]

            else:
                # I shouldn't be here!
                self.error()
            
            return self.attributes
        
        if self.symbol.name == "deklaracija_parametra":
            if len(self.children) == 4 and  self.children[0].symbol.name == "ime_tipa" and self.children[1].symbol.name == "IDN" and self.children[2].symbol.name == "L_UGL_ZAGRADA" and \
               self.children[3].symbol.name == "D_UGL_ZAGRADA":
                
                child_attributes = self.children[0].check()
                if not "type" in child_attributes.keys() or not isinstance(child_attributes["type"], DataType):
                    self.error()

                if child_attributes["type"].type == "void":
                    self.error()

                self.attributes["type"] = DataType(child_attributes["type"].type, child_attributes["type"].is_const, True)
                self.attributes["name"] = self.children[1].symbol.value["str"]

            elif self.children[0].symbol.name == "ime_tipa" and self.children[1].symbol.name == "IDN":

                child_attributes = self.children[0].check()
                if not "type" in child_attributes.keys() or not isinstance(child_attributes["type"], DataType):
                    self.error()

                if child_attributes["type"].type == "void":
                    self.error()

                self.attributes["type"] = child_attributes["type"]
                self.attributes["name"] = self.children[1].symbol.value["str"]

            else:
                # I shouldn't be here!
                self.error()
            
            return self.attributes
        
        if self.symbol.name == "lista_deklaracija":
            for child in self.children:
                child.check()

            return self.attributes

        if self.symbol.name == "deklaracija":
            if len(self.children) == 3 and self.children[0].symbol.name == "ime_tipa" and self.children[1].symbol.name == "lista_init_deklaratora" and \
               self.children[2].symbol.name == "TOCKAZAREZ":
                
                child_attributes = self.children[0].check()

                self.children[1].attributes["ntype"] = child_attributes["type"]
                self.children[1].check()

            else:
                # I shouldn't be here!
                self.error()
            
            return self.attributes
        
        if self.symbol.name == "lista_init_deklaratora":
            if self.children[0].symbol.name == "init_deklarator":
                self.children[0].attributes["ntype"] = self.attributes["ntype"]
                self.children[0].check()

            elif len(self.children) == 3 and self.children[0].symbol.name == "lista_init_deklaratora" and self.children[1].symbol.name == "ZAREZ" and \
                 self.children[2].symbol.name == "init_deklarator":
                self.children[0].attributes["ntype"] = self.attributes["ntype"]
                self.children[0].check()

                self.children[2].attributes["ntype"] = self.attributes["ntype"]
                self.children[2].check()

            else:
                # I shouldn't be here!
                self.error()
            
            return self.attributes
        
        if self.symbol.name == "init_deklarator":
            if len(self.children) == 3 and self.children[0].symbol.name == "izravni_deklarator" and self.children[1].symbol.name == "OP_PRIDRUZI" and \
               self.children[2].symbol.name == "inicijalizator":
                          
                self.children[0].attributes["ntype"] = self.attributes["ntype"]
                attr1 = self.children[0].check()

                attr2 = self.children[2].check()

                if not isinstance(attr1["type"], DataType):
                    self.error()

                if "type" in attr2.keys() and not isinstance(attr2["type"], DataType):
                    self.error()

                if not attr1["type"].is_array:
                    if not attr2["type"].is_implicitly_castable(attr1["type"]):
                        self.error()

                    # code generation
                    if SynTreeNode.eval_mode:
                        id = SynTreeNode.asm_gen.init_global_var(attr1["identifier"], 4, attr2["eval_value"])
                        self.children[0].scope.declarations[attr1["identifier"]].id = id
                    else:
                        SynTreeNode.asm_gen.pop("R0")
                        id = SynTreeNode.asm_gen.alloc(attr1["identifier"], 4)
                        self.children[0].scope.declarations[attr1["identifier"]].id = id
                        SynTreeNode.asm_gen.store("R0", attr1["identifier"], id)
                else:
                    if not "types" in attr2.keys() or not "element_count" in attr2.keys():
                        self.error()

                    if attr2["element_count"] > attr1["element_count"]:
                        self.error()

                    for type in attr2["types"]:
                        if not type.is_implicitly_castable(DataType(attr1["type"].type)):
                            self.error()

                    # code generation
                    if SynTreeNode.eval_mode:
                        id = SynTreeNode.asm_gen.init_global_array(attr1["identifier"], attr1["element_count"], attr2["eval_value"])
                        self.children[0].scope.declarations[attr1["identifier"]].id = id
                    else:
                        id = SynTreeNode.asm_gen.alloc_array(attr1["identifier"], attr1["element_count"])
                        self.children[0].scope.declarations[attr1["identifier"]].id = id
                        # todo: fill array

            elif self.children[0].symbol.name == "izravni_deklarator":

                self.children[0].attributes["ntype"] = self.attributes["ntype"]
                child_attributes = self.children[0].check()

                if not isinstance(child_attributes["type"], FunctionType) and child_attributes["type"].is_const:
                    self.error()

                # code generation
                if not child_attributes["type"].is_array:
                    if SynTreeNode.eval_mode:
                        id = SynTreeNode.asm_gen.init_global_var(child_attributes["identifier"], 4)
                        self.children[0].scope.declarations[child_attributes["identifier"]].id = id
                    else:
                        SynTreeNode.asm_gen.pop("R0")
                        id = SynTreeNode.asm_gen.alloc(child_attributes["identifier"], 4)
                        self.children[0].scope.declarations[child_attributes["identifier"]].id = id

                else:
                    if SynTreeNode.eval_mode:
                        id = SynTreeNode.asm_gen.init_global_array(child_attributes["identifier"], child_attributes["element_count"])
                        self.children[0].scope.declarations[child_attributes["identifier"]].id = id
                    else:
                        id = SynTreeNode.asm_gen.alloc_array(child_attributes["identifier"], child_attributes["element_count"])
                        self.children[0].scope.declarations[child_attributes["identifier"]].id = id    

            else:
                # I shouldn't be here!
                self.error()
            
            return self.attributes
        
        if self.symbol.name == "izravni_deklarator":

            if len(self.children) == 4 and self.children[0].symbol.name == "IDN" and self.children[1].symbol.name == "L_UGL_ZAGRADA" and \
               self.children[2].symbol.name == "BROJ" and self.children[3].symbol.name == "D_UGL_ZAGRADA":
                
                identifier = self.children[0].symbol.value["str"]
                number = int(self.children[2].symbol.value["str"])

                if self.attributes["ntype"].type == "void":
                    self.error()

                if self.scope.is_declared_locally(identifier):
                    self.error()

                if number <= 0 or number > 1024:
                    self.error()

                self.attributes["type"] = DataType(self.attributes["ntype"].type, self.attributes["ntype"].is_const, True, number)
                self.attributes["element_count"] = number
                self.attributes["identifier"] = identifier

                self.scope.declarations[identifier] = self.attributes["type"]

            elif len(self.children) == 4 and self.children[0].symbol.name == "IDN" and self.children[1].symbol.name == "L_ZAGRADA" and \
                 self.children[2].symbol.name == "KR_VOID" and self.children[3].symbol.name == "D_ZAGRADA":
                
                identifier = self.children[0].symbol.value["str"]
                ftype = FunctionType(self.attributes["ntype"], [])

                if self.scope.is_declared_locally(identifier) and self.scope.get(identifier).type != ftype:
                    self.error()

                self.attributes["type"] = ftype
                self.attributes["identifier"] = identifier

                self.scope.declarations[identifier] = Function(ftype)

            elif len(self.children) == 4 and self.children[0].symbol.name == "IDN" and self.children[1].symbol.name == "L_ZAGRADA" and \
                 self.children[2].symbol.name == "lista_parametara" and self.children[3].symbol.name == "D_ZAGRADA":
                
                param_attrs = self.children[2].check()

                identifier = self.children[0].symbol.value["str"]
                ftype = FunctionType(self.attributes["ntype"], param_attrs["types"])

                if self.scope.is_declared_locally(identifier) and self.scope.get(identifier).type != ftype:
                    self.error()

                self.attributes["type"] = ftype
                self.attributes["identifier"] = identifier

                self.scope.declarations[identifier] = Function(ftype)

            elif self.children[0].symbol.name == "IDN":

                if self.attributes["ntype"].type == "void":
                    self.error()

                identifier = self.children[0].symbol.value["str"]

                if self.scope.is_declared_locally(identifier):
                    self.error()

                self.attributes["type"] = self.attributes["ntype"]
                self.attributes["identifier"] = identifier

                self.scope.declarations[identifier] = self.attributes["type"]

            else:
                # I shouldn't be here!
                self.error()
            
            return self.attributes
        
        if self.symbol.name == "inicijalizator":
            if self.children[0].symbol.name == "izraz_pridruzivanja":
                child_attributes = self.children[0].check()

                is_str_literal = False
                tmp_node = self.children[0]
                while True:
                    if tmp_node.symbol.name == "NIZ_ZNAKOVA":
                        is_str_literal = True
                        break

                    if len(tmp_node.children) != 1:
                        break

                    tmp_node = tmp_node.children[0]

                if isinstance(child_attributes["type"], DataType) and is_str_literal:
                    self.attributes["types"] = [DataType("char") for i in range(child_attributes["type"].element_count)]
                    self.attributes["element_count"] = child_attributes["type"].element_count
                else:
                    self.attributes["type"] = child_attributes["type"]

                # code generation
                if SynTreeNode.eval_mode:
                    self.attributes["eval_value"] = child_attributes["eval_value"]

            elif len(self.children) == 3 and self.children[0].symbol.name == "L_VIT_ZAGRADA" and self.children[1].symbol.name == "lista_izraza_pridruzivanja" and \
                 self.children[2].symbol.name == "D_VIT_ZAGRADA":
                
                child_attributes = self.children[1].check()
                self.attributes["element_count"] = child_attributes["element_count"]
                self.attributes["types"] = child_attributes["types"]

                if SynTreeNode.eval_mode:
                    self.attributes["eval_value"] = child_attributes["eval_value"]

            else:
                # I shouldn't be here!
                self.error()
            
            return self.attributes
        
        if self.symbol.name == "lista_izraza_pridruzivanja":
            if self.children[0].symbol.name == "izraz_pridruzivanja":
                child_attributes = self.children[0].check()
                self.attributes["types"] = [child_attributes["type"]]
                self.attributes["element_count"] = 1

                # code generation
                if SynTreeNode.eval_mode:
                    self.attributes["eval_value"] = [child_attributes["eval_value"]]

            elif len(self.children) == 3 and self.children[0].symbol.name == "lista_izraza_pridruzivanja" and self.children[1].symbol.name == "ZAREZ" and \
                 self.children[2].symbol.name == "izraz_pridruzivanja":
                
                attr1 = self.children[0].check()
                attr2 = self.children[2].check()

                self.attributes["types"] = attr1["types"] + [attr2["type"]]
                self.attributes["element_count"] = attr1["element_count"] + 1

                # code generation
                if SynTreeNode.eval_mode:
                    self.attributes["eval_value"] = attr1["eval_value"] + [attr2["eval_value"]]
            
            else:
                # I shouldn't be here!
                self.error()
            
            return self.attributes

        self.error()

        return {}

                

