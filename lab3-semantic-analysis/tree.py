from dataclasses import dataclass
from typing import Any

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

            elif self.children[0].symbol.name  == "ZNAK":
                literal = self.children[0].symbol.value["str"]
                if len(literal) > 3 and not literal in ["'\\t'", "'\\n'", "'\\0'", "'\\''", "'\\\"'", "'\\\\'"]:
                    self.error()

                self.attributes["type"] = DataType("char")
                self.attributes["l_expression"] = 0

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
            if self.children[0].symbol.name  == "primarni_izraz":
                child_attributes = self.children[0].check()

                self.attributes["type"] = child_attributes["type"]
                self.attributes["l_expression"] = child_attributes["l_expression"]

                if child_attributes["valid"] == False:
                    self.attributes["valid"] = False
                    self.error()

            elif len(self.children) == 4 and self.children[0].symbol.name == "postfiks_izraz" and self.children[1].symbol.name == "L_UGL_ZAGRADA" and self.children[2].symbol.name == "izraz" and self.children[3].symbol.name == "D_UGL_ZAGRADA":
                child_attributes = self.children[0].check()
                if not isinstance(child_attributes["type"], DataType) or not child_attributes["type"].is_array:
                    self.error()
                
                index_expr_attributes = self.children[2].check()
                if not isinstance(index_expr_attributes["type"], DataType) or not index_expr_attributes["type"].is_implicitly_castable(DataType("int")):
                    self.error()
                
                self.attributes["type"] = DataType(child_attributes["type"].type, False, child_attributes["type"].is_const)
                self.attributes["l_expression"] = not self.attributes["type"].is_const

            elif len(self.children) == 3 and self.children[0].symbol.name == "postfiks_izraz" and self.children[1].symbol.name == "L_ZAGRADA" and self.children[2].symbol.name == "D_ZAGRADA":
                child_attributes = self.children[0].check()
                if not (isinstance(child_attributes["type"], FunctionType) and len(child_attributes["type"].param_types) == 0):
                    self.error() 
                
                self.attributes["type"] = child_attributes["type"].return_type
                self.attributes["l_expression"] = 0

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

            elif self.children[0].symbol.name == "postfiks_izraz" and self.children[1].symbol.name in ["OP_INC", "OP_DEC"]:
                child_attributes = self.children[0].check()

                if child_attributes["l_expression"] == 0 or not child_attributes["type"].is_implicitly_castable(DataType("int")):
                    self.error()
                
                self.attributes["type"] = DataType("int")
                self.attributes["l_expression"] = 0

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

            elif (self.children[0].symbol.name in ["OP_INC", "OP_DEC"]) and self.children[1].symbol.name == "unarni_izraz":
                self.attributes["type"] = DataType("int")
                self.attributes["l_expression"] = 0

                child_attributes = self.children[1].check()

                if not isinstance(child_attributes["type"], DataType):
                    self.error()

                if child_attributes["l_expression"] == 0 or not child_attributes["type"].is_implicitly_castable(DataType("int")):
                    self.error()
            
            elif self.children[0].symbol.name == "unarni_operator" and self.children[1].symbol.name == "cast_izraz":
                self.attributes["type"] = DataType("int")
                self.attributes["l_expression"] = 0

                child_attributes = self.children[1].check()

                if not isinstance(child_attributes["type"], DataType):
                    self.error()

                if not child_attributes["type"].is_implicitly_castable(DataType("int")):
                    self.error()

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
            
            elif self.children[0].symbol.name == "L_ZAGRADA" and self.children[1].symbol.name == "ime_tipa" and self.children[2].symbol.name == "D_ZAGRADA" and self.children[3].symbol.name == "cast_izraz":
                cast_type_attributes = self.children[1].check()
                expr_attributes = self.children[3].check()

                if not isinstance(expr_attributes["type"], DataType) or expr_attributes["type"].is_array:
                    self.error()

                if not expr_attributes["type"].is_explicitly_castable(cast_type_attributes["type"]):
                    self.error()

                self.attributes["type"] = cast_type_attributes["type"]
                self.attributes["l_expression"] = 0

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

            elif self.children[0].symbol.name == "jednakosni_izraz" and self.children[1].symbol.name in ["OP_EQ", "OP_NEQ"] and self.children[2].symbol.name == "odnosni_izraz":
                self.attributes["type"] = DataType("int")
                self.attributes["l_expression"] = 0

                child_attributes = self.children[0].check()
                if not "type" in child_attributes.keys() or not isinstance(child_attributes["type"], DataType) or not child_attributes["type"].is_implicitly_castable(DataType("int")):
                    self.error()

                child_attributes = self.children[2].check()
                if not "type" in child_attributes.keys() or not isinstance(child_attributes["type"], DataType) or not child_attributes["type"].is_implicitly_castable(DataType("int")):
                    self.error()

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

            elif self.children[0].symbol.name == "log_i_izraz" and self.children[1].symbol.name == "OP_I" and self.children[2].symbol.name == "bin_ili_izraz":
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

            elif self.children[0].symbol.name == "log_ili_izraz" and self.children[1].symbol.name == "OP_ILI" and self.children[2].symbol.name == "log_i_izraz":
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

            elif self.children[0].symbol.name == "izraz" and self.children[1].symbol.name == "ZAREZ" and self.children[2].symbol.name == "izraz_pridruzivanja":
                self.children[0].check()
                
                child_attributes = self.children[2].check()
                
                self.atrributes["type"] = child_attributes["type"]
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

                child_attributes = self.children[4].check()
            
            elif len(self.children) == 7 and self.children[0].symbol.name == "KR_IF" and self.children[1].symbol.name == "L_ZAGRADA" and self.children[2].symbol.name == "izraz" and self.children[3].symbol.name == "D_ZAGRADA" and self.children[4].symbol.name == "naredba" and self.children[5].symbol.name == "KR_ELSE" and self.children[6].symbol.name == "naredba":
                child_attributes = self.children[2].check()
                if not "type" in child_attributes.keys() or not isinstance(child_attributes["type"], DataType):
                    self.error()

                if not child_attributes["type"].is_implicitly_castable(DataType("int")):
                    self.error()

                self.children[4].check()
                self.children[6].check()
                
            else: #Error, this should never happen
                self.attributes["valid"] == False
                self.error()

            self.attributes["valid"] = True
            return self.attributes

        if self.symbol.name == "naredba_petlje":
            if self.children[0].symbol.name == "KR_WHILE" and self.children[1].symbol.name == "L_ZAGRADA" and self.children[2].symbol.name == "izraz" and self.children[3].symbol.name == "D_ZAGRADA" and self.children[4].symbol.name == "naredba":
                child_attributes = self.children[2].check()
                if not "type" in child_attributes.keys() or not isinstance(child_attributes["type"], DataType):
                    self.error()

                if not child_attributes["type"].is_implicitly_castable(DataType("int")):
                    self.error()

                self.children[4].check()

            elif self.children[0].symbol.name == "KR_FOR" and self.children[1].symbol.name == "L_ZAGRADA" and self.children[2].symbol.name == "izraz_naredba" and self.children[3].symbol.name == "izraz_naredba" and self.children[4].symbol.name == "D_ZAGRADA" and self.children[5].symbol.name == "naredba":
                self.children[2].check()

                child_attributes = self.children[3].check()
                if not "type" in child_attributes.keys() or not isinstance(child_attributes["type"], DataType):
                    self.error()

                if not child_attributes["type"].is_implicitly_castable(DataType("int")):
                    self.error()

                self.children[5].check()

            elif self.children[0].symbol.name == "KR_FOR" and self.children[1].symbol.name == "L_ZAGRADA" and self.children[2].symbol.name == "izraz_naredba" and self.children[3].symbol.name == "izraz_naredba" and self.children[4].symbol.name == "izraz" and self.children[5].symbol.name == "D_ZAGRADA" and self.children[6].symbol.name == "naredba":
                self.children[2].check()

                child_attributes = self.children[3].check()
                if not "type" in child_attributes.keys() or not isinstance(child_attributes["type"], DataType) or not child_attributes["type"].is_implicitly_castable(DataType("int")):
                    self.error()

                self.children[4].check()

                self.children[6].check()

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
            self.children[0].check()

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

                self.children[5].check()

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

                self.children[5].check()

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
                else:
                    if not "types" in attr2.keys() or not "element_count" in attr2.keys():
                        self.error()

                    if attr2["element_count"] > attr1["element_count"]:
                        self.error()

                    for type in attr2["types"]:
                        if not type.is_implicitly_castable(DataType(attr1["type"].type)):
                            self.error()

            elif self.children[0].symbol.name == "izravni_deklarator":

                self.children[0].attributes["ntype"] = self.attributes["ntype"]
                child_attributes = self.children[0].check()

                if not isinstance(child_attributes["type"], FunctionType) and child_attributes["type"].is_const:
                    self.error()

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

                self.scope.declarations[identifier] = self.attributes["type"]

            elif len(self.children) == 4 and self.children[0].symbol.name == "IDN" and self.children[1].symbol.name == "L_ZAGRADA" and \
                 self.children[2].symbol.name == "KR_VOID" and self.children[3].symbol.name == "D_ZAGRADA":
                
                identifier = self.children[0].symbol.value["str"]
                ftype = FunctionType(self.attributes["ntype"], [])

                if self.scope.is_declared_locally(identifier) and self.scope.get(identifier).type != ftype:
                    self.error()

                self.attributes["type"] = ftype

                self.scope.declarations[identifier] = Function(ftype)

            elif len(self.children) == 4 and self.children[0].symbol.name == "IDN" and self.children[1].symbol.name == "L_ZAGRADA" and \
                 self.children[2].symbol.name == "lista_parametara" and self.children[3].symbol.name == "D_ZAGRADA":
                
                param_attrs = self.children[2].check()

                identifier = self.children[0].symbol.value["str"]
                ftype = FunctionType(self.attributes["ntype"], param_attrs["types"])

                if self.scope.is_declared_locally(identifier) and self.scope.get(identifier).type != ftype:
                    self.error()

                self.attributes["type"] = ftype

                self.scope.declarations[identifier] = Function(ftype)

            elif self.children[0].symbol.name == "IDN":

                if self.attributes["ntype"].type == "void":
                    self.error()

                identifier = self.children[0].symbol.value["str"]

                if self.scope.is_declared_locally(identifier):
                    self.error()

                self.attributes["type"] = self.attributes["ntype"]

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

            elif len(self.children) == 3 and self.children[0].symbol.name == "L_VIT_ZAGRADA" and self.children[1].symbol.name == "lista_izraza_pridruzivanja" and \
                 self.children[2].symbol.name == "D_VIT_ZAGRADA":
                
                child_attributes = self.children[1].check()
                self.attributes["element_count"] = child_attributes["element_count"]
                self.attributes["types"] = child_attributes["types"]

            else:
                # I shouldn't be here!
                self.error()
            
            return self.attributes
        
        if self.symbol.name == "lista_izraza_pridruzivanja":
            if self.children[0].symbol.name == "izraz_pridruzivanja":
                child_attributes = self.children[0].check()
                self.attributes["types"] = [child_attributes["type"]]
                self.attributes["element_count"] = 1

            elif len(self.children) == 3 and self.children[0].symbol.name == "lista_izraza_pridruzivanja" and self.children[1].symbol.name == "ZAREZ" and \
                 self.children[2].symbol.name == "izraz_pridruzivanja":
                
                attr1 = self.children[0].check()
                attr2 = self.children[2].check()

                self.attributes["types"] = attr1["types"] + [attr2["type"]]
                self.attributes["element_count"] = attr1["element_count"] + 1
            
            else:
                # I shouldn't be here!
                self.error()
            
            return self.attributes

        self.error()

        return {}

                

