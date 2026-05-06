class AssemblyGenerator:
    def __init__(self, file):
        self.file = file
        self.function = None
        self.current_big_number = 1 #Id for bigger values labels
        self.big_numbers = dict()
        self.current_id = 1 #Id for every variable
        self.variables = dict()
        self.is_array_param = dict()
        self.current_loop = 1   #Id for each loop
        self.current_if = 1
        self.global_variables = dict()

    def push(self, register):
        line = "        PUSH " + str(register) + "\n"   #push from register to stack
        self.file.write(line)
        return

    def pop(self, register):
        line = "        POP " + str(register) + "\n"    #pop from stack to register
        self.file.write(line)
        return
    
    def load(self, register, variable, id):
        if (variable, id) in self.variables:
            offset = self.variables[(variable, id)]

            if offset < 0:
                line = "        LOAD " + str(register) + ", (R5-0" + str(hex(-offset))[2:] + ")\n"    #load value from frame pointer - offset
            else:
                line = "        LOAD " + str(register) + ", (R5+0" + str(hex(offset))[2:] + ")\n"    #load value from frame pointer + offset
        
        else:
            if id != -1:
                line = "        LOAD " + str(register) + ", (G_" + str(variable) + ")\n"    #load value from frame label(global)
            else:
                line = "        LOAD " + str(register) + ", (" + variable + ")\n"    #load value from frame label(global)

        self.file.write(line)
        return
    
    def load_array_element(self, register, variable, id):
        if (variable, id) in self.variables:
            offset = self.variables[(variable, id)]
            line = "        PUSH R2\n" #Store context of R2
            self.file.write(line)
            line = "        PUSH R3\n" #Store context of R3
            self.file.write(line)

            if (variable, id) in self.is_array_param and self.is_array_param[(variable, id)]:
                self.load("R3", variable, id)
            else:
                line = "        MOVE R5, R3\n"
                self.file.write(line)

            line = "        SHL R2, 2, R2\n" #Multiply by 4
            self.file.write(line)
            line = "        SUB R3, R2, R3\n" #Subtract array index from R3
            self.file.write(line)
            if not ((variable, id) in self.is_array_param and self.is_array_param[(variable, id)]):
                if offset < 0:
                    line = "        LOAD " + str(register) + ", (R3-0" + str(hex(-offset))[2:] + ")\n"
                else:
                    line = "        LOAD " + str(register) + ", (R3+0" + str(hex(offset))[2:] + ")\n"
            else:
                line = "        LOAD " + str(register) + ", (R3)\n"

            self.file.write(line)
            line = "        POP R3\n" #Restore R3 context
            self.file.write(line)
            line = "        POP R2\n"  #Restore R2 context
            self.file.write(line)

        else:
            if id != -1:
                line = "        PUSH R2\n"  #Store context of R2
                self.file.write(line)
                line = "        PUSH R3\n"  #Store context of R3
                self.file.write(line)
                line = "        SHL R2, 2, R2\n" #Multiply by 4
                self.file.write(line)
                line = "        MOVE G_" + str(variable) + ", R3\n" #Move label into R3
                self.file.write(line)
                line = "        ADD R3, R2, R3\n" #Add offset to label adress
                self.file.write(line)
                line = "        LOAD " + str(register) + ", (R3)\n" #Load into register desired element
                self.file.write(line)
                line = "        POP R3\n" #Restore R3 context
                self.file.write(line)
                line = "        POP R2\n"  #Restore R2 context
                self.file.write(line)

    
    def store(self, register, variable, id):
        if self.function != None:
            if (variable, id) in self.variables:
                offset = self.variables[(variable, id)]

                if offset < 0:
                    line = "        STORE " + str(register) + ", (R5-0" + str(hex(-offset))[2:] + ")\n"   #store value on place frame pointer + offset
                else:
                    line = "        STORE " + str(register) + ", (R5+0" + str(hex(offset))[2:] + ")\n"   #store value on place frame pointer + offset
        
            else:
                line = "        STORE " + str(register) + ", (G_" + str(variable)+ ")\n"   #store value on label

        self.file.write(line)
        return

    def get_offset(self, variable, id):
        if (variable, id) in self.variables:
            return self.variables[(variable, id)]
        else:
            return None

    def store_array_element(self, register, variable, id):
        if self.function != None:
            if (variable, id) in self.variables:
                offset = self.variables[(variable, id)]
                line = "        PUSH R2\n" #Store context of R2
                self.file.write(line)
                line = "        PUSH R3\n" #Store context of R3
                self.file.write(line)

                if (variable, id) in self.is_array_param and self.is_array_param[(variable, id)]:
                    self.load("R3", variable, id)
                else:
                    line = "        MOVE R5, R3\n"
                    self.file.write(line)

                line = "        SHL R2, 2, R2\n" #Multiply by 4
                self.file.write(line)
                line = "        SUB R3, R2, R3\n" #Subtract array index from frame pointer
                self.file.write(line)
                if not ((variable, id) in self.is_array_param and self.is_array_param[(variable, id)]):
                    if offset < 0:
                        line = "        STORE " + str(register) + ", (R3-0" + str(hex(-offset))[2:] + ")\n"
                    else:
                        line = "        STORE " + str(register) + ", (R3+0" + str(hex(offset))[2:] + ")\n"
                else:
                    line = "        STORE " + str(register) + ", (R3)\n"
                self.file.write(line)
                line = "        POP R3\n" #Restore R3 context
                self.file.write(line)
                line = "        POP R2\n"  #Restore R2 context
                self.file.write(line)

            else:
                line = "        PUSH R2\n"  #Store context of R2
                self.file.write(line)
                line = "        PUSH R3\n"  #Store context of R3
                self.file.write(line)
                line = "        SHL R2, 2, R2\n" #Multiply by 4
                self.file.write(line)
                line = "        MOVE G_" + str(variable) + ", R3\n" #Move label into R3
                self.file.write(line)
                line = "        ADD R3, R2, R3\n" #Add offset to label adress
                self.file.write(line)
                line = "        STORE " + str(register) + ", (R3)\n" #Store into register desired element
                self.file.write(line)
                line = "        POP R3\n" #Restore R3 context
                self.file.write(line)
                line = "        POP R2\n"  #Restore R2 context
                self.file.write(line)

        return 

    def move(self, reg_a, reg_b):
        line = "        MOVE " + reg_a + ", " + reg_b + "\n"
        self.file.write(line)

    def move_imm(self, register, value, dec=True):
        if value <= 511 and value >= -511:    #Storing small values is normal
            line = "        MOVE " + ("%D " if dec else "") + str(value) + ", " + register + "\n"
            self.file.write(line)

        else:   #Storing bigger values needs loading
            label = "BIG_" + str(self.current_big_number)
            self.current_big_number = self.current_big_number + 1
            self.big_numbers[label] = value
            self.load(register, label, -1)

        return

    def add(self, reg_a, reg_b, reg_res):
        line = "        ADD " + reg_a + ", " + reg_b + ", " + reg_res + "\n"
        self.file.write(line)

    def add_imm(self, reg_a, value, reg_res):
        line = "        ADD " + reg_a + ", %D " + str(value) + ", " + reg_res + "\n"
        self.file.write(line)

    def sub(self, reg_a, reg_b, reg_res):
        line = "        SUB " + reg_a + ", " + reg_b + ", " + reg_res + "\n"
        self.file.write(line)

    def sub_imm(self, reg_a, value, reg_res):
        line = "        SUB " + reg_a + ", %D " + str(value) + ", " + reg_res + "\n"
        self.file.write(line)

    def bitand(self, reg_a, reg_b, reg_res):
        line = "        AND " + reg_a + ", " + reg_b + ", " + reg_res + "\n"
        self.file.write(line)

    def bitor(self, reg_a, reg_b, reg_res):
        line = "        OR " + reg_a + ", " + reg_b + ", " + reg_res + "\n"
        self.file.write(line)

    def bitxor(self, reg_a, reg_b, reg_res):
        line = "        XOR " + reg_a + ", " + reg_b + ", " + reg_res + "\n"
        self.file.write(line)

    def cmp(self, reg_a, reg_b):
        line = "        CMP " + reg_a + ", " + reg_b + "\n"
        self.file.write(line)

    def cmp_imm(self, reg_a, value):
        line = "        CMP " + reg_a + ", %D " + str(value) + "\n"
        self.file.write(line)

    def call_func(self, func_name):
        line = "        CALL F_" + func_name.upper() + "\n"
        self.file.write(line)

    def call_cleanup(self, param_byte_count):
        line = "        ADD R7, %D " + str(param_byte_count) + ", R7\n"
        self.file.write(line)

    def write_big_numbers(self):
        for label in self.big_numbers:
            line = label + " DW %D " + str(self.big_numbers[label]) + "\n"
            self.file.write(line)
        
        return

    def alloc(self, variable, number_of_bytes):
        current_offset = 0
        for (var, id) in self.variables:  #find all offsets that are < 0 (local variables) and add them
            if self.variables[(var, id)] < current_offset:
                current_offset = self.variables[(var, id)]

        self.variables[(variable, self.current_id)] = current_offset - number_of_bytes
        self.current_id = self.current_id + 1

        line = "        SUB R7, %D " + str(number_of_bytes) + ", R7\n"  #reduce stack pointer by neccessary memory space  

        self.file.write(line)
        return self.current_id - 1
    

    def alloc_array(self, variable, number_of_elements):
        current_offset = 0
        for (var, id) in self.variables:  #find all offsets that are < 0 (local variables) and add them
            if self.variables[(var, id)] < current_offset:
                current_offset = self.variables[(var, id)]

        self.variables[(variable, self.current_id)] = current_offset - 4
        self.current_id = self.current_id + 1
        
        line = "        SUB R7, %D " + str(number_of_elements * 4) + ", R7\n"
        self.file.write(line)
        return self.current_id - 1     
        

    def init_global_array(self, variable, number_of_elements, value=[]):
        self.current_id = self.current_id + 1
        label = variable[:min(5, len(variable))]
        line = "G_" + label + " DW "
        
        for v in value:
            line = line + f"%D {v}, "


        for i in range(len(value), number_of_elements):
            line = line + "0, "

        line = line + "\n"
        self.file.write(line)
        return self.current_id - 1
        

    def init_global_var(self, variable, number_of_bytes, value=0):
        self.current_id = self.current_id + 1
        label = variable[:min(5, len(variable))]
        line = "G_" + label + " DW %D " + str(value) + "\n" 
        self.file.write(line)
        return self.current_id - 1
    
    def add_label(self, label):
        l = len(label)
        line = str(label[:min(7, l)]) +  "\n"
        self.file.write(line)
    
    def function_start(self, function_name, params):
        self.add_label("F_" + function_name.upper())
        self.push("R0") #store context
        self.push("R1")
        self.push("R2")
        self.push("R5")
        self.function = function_name

        context_size = 4 * 4
        ret_addr_size = 4
        current_off = 0

        ids = []

        rev_params = list(reversed(params))

        for i in range(len(params)):    #offsets of params are > 0, but while adding params, there are no other variables
            param = rev_params[i]
            param_name = param[0]
            number_of_bytes = param[1]
            is_array = param[2]
            self.variables[(param_name, self.current_id)] = context_size + ret_addr_size + current_off
            self.is_array_param[(param_name, self.current_id)] = is_array
            ids.append(self.current_id)
            self.current_id += 1
            current_off += number_of_bytes

        line = "        MOVE R7, R5\n" #move stack pointer register to frame pointer register
        self.file.write(line)
        return list(reversed(ids))
    
    def function_end(self):
        self.variables.clear()
        self.is_array_param.clear()
        return
    
    def function_return(self):
        line = "        MOVE R5, R7\n" #move frame pointer register to stack
        self.file.write(line)

        self.pop("R5")  #restore context
        self.pop("R2")
        self.pop("R1")
        self.pop("R0")

        self.file.write("        RET\n")   #return to line after CALL
        return
    
    def loop_start(self):
        line = "LP_S_" + str(self.current_loop) + "\n"
        self.file.write(line)
        self.current_loop = self.current_loop + 1
        return self.current_loop - 1
    
    def loop_end(self, id):
        line = "LP_E_" + str(id) + "\n"
        self.file.write(line)
        return

    def loop_break(self, id, condition=""):
        line = "        JP" + ("_" + condition if len(condition) > 0 else "") + " LP_E_" + str(id) + "\n"
        self.file.write(line)
        return
    
    def loop_continue(self, id):
        line = "        JP LP_S_" + str(id) + "\n"
        self.file.write(line)
        return
    
    def if_start(self):
        line = "IF_" + str(self.current_if) + "_S\n"
        self.file.write(line)

        self.current_if = self.current_if + 1
        return self.current_if - 1

    def if_skip(self, id, condition=""):
        line = "        JP" + ("_" + condition if len(condition) > 0 else "") + f" IF_{id}_E" + "\n"
        self.file.write(line)
    
    def if_end(self, id):
        line = "IF_" + str(id) + "_E\n"
        self.file.write(line)
        return
    
    def else_start(self, id):
        line = "EL_" + str(id) + "_S\n"
        self.file.write(line)
        return
    
    def else_enter(self, id, condition=""):
        line = "        JP" + ("_" + condition if len(condition) > 0 else "") + " EL_" + str(id) +"_S\n"
        self.file.write(line)
        return 
