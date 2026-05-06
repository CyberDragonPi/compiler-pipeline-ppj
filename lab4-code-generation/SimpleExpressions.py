from typing import Any

class SimpleExpressions:
    @staticmethod
    def write_add_func(file):
        #Argumente treba pushati na stog prije poziva
        #A nakon poziva treba uvecati R7 za 8
        file.write("LAB_ADD PUSH R0 ; spremanje konteksta R0\n")
        file.write("        PUSH R1 ; spremanje konteksta R1\n")
        file.write("        LOAD R0, (R7+10)\n")
        file.write("        LOAD R1, (R7+0C)\n")
        file.write("        ADD R0, R1, R6\n")
        file.write("        POP R1 ; obnavljanje konteksta R0\n")
        file.write("        POP R0 ; obnavljanje konteksta R1\n")
        file.write("        RET\n\n")
        return
    
    
    @staticmethod
    def write_subtract_func(file):
        #Argumente treba pushati na stog prije poziva
        #A nakon poziva treba uvecati R7 za 8
        file.write("LAB_SUB PUSH R0 ; spremanje konteksta R0 \n")
        file.write("        PUSH R1 ; spremanje konteksta R1\n")
        file.write("        LOAD R0, (R7+10)\n")
        file.write("        LOAD R1, (R7+0C)\n")
        file.write("        SUB R0, R1, R6\n")
        file.write("        POP R1 ; obnavljanje konteksta R0\n")
        file.write("        POP R0 ; obnavljanje konteksta R1\n")
        file.write("        RET\n\n")
        return
    

    @staticmethod
    def write_multiply_func(file):
        #Argumente treba pushati na stog prije poziva
        #A nakon poziva treba uvecati R7 za 8
        file.write("F_LAB_MUL PUSH R0 ; spremanje konteksta R0\n")
        file.write("        PUSH R1 ; spremanje konteksta R1\n")
        file.write("        PUSH R2 ; spremanje konteksta R2\n")
        file.write("        LOAD R0, (R7+14)\n")
        file.write("        LOAD R1, (R7+10)\n")
        file.write("        MOVE %D 0, R2 ;provjeravamo predznak\n")
        file.write("        MOVE %D 0, R6 ;apsolutna vrijednost\n")
        file.write("        CMP R0, 0   ;provjera predznaka lijevog\n")
        file.write("        JP_SGE MUL_OT\n")
        file.write("        ADD R2, 1, R2\n")
        file.write("        SUB R6, R0, R0\n")
        file.write("MUL_OT  CMP R1, 0   ;provjera predznaka desnog\n")
        file.write("        JP_SGE MUL_LP\n")
        file.write("        ADD R2, 1, R2\n")
        file.write("        SUB R6, R1, R1\n")
        file.write("MUL_LP  CMP R1, 0\n")
        file.write("        JP_EQ MUL_SIG\n")
        file.write("        SUB R1, 1, R1\n")
        file.write("        ADD R6, R0, R6\n")
        file.write("        JP MUL_LP\n")
        file.write("MUL_SIG CMP R2, 1\n")
        file.write("        JP_NE MUL_RET \n")
        file.write("        SUB R1, R6, R6\n")
        file.write("MUL_RET POP R2 ; obnavljanje konteksta R2\n")
        file.write("        POP R1 ; obnavljanje konteksta R1\n")
        file.write("        POP R0 ; obnavljanje konteksta R0\n")
        file.write("        RET\n\n")
        return
    
    @staticmethod
    def write_divide_func(file):
        #Argumente treba pushati na stog prije poziva
        #A nakon poziva treba uvecati R7 za 8
        file.write("F_LAB_DIV PUSH R0 ; spremanje konteksta R0\n")
        file.write("        PUSH R1 ; spremanje konteksta R1\n")
        file.write("        PUSH R2 ; spremanje konteksta R2\n")
        file.write("        LOAD R0, (R7+14)\n")
        file.write("        LOAD R1, (R7+10)\n")
        file.write("        MOVE %D 0, R2 ;provjeravamo predznak\n")
        file.write("        MOVE %D 0, R6\n")
        file.write("        CMP R0, 0   ;provjera predznaka lijevog\n")
        file.write("        JP_SGE DIV_OT\n")
        file.write("        ADD R2, 1, R2\n")
        file.write("        SUB R6, R0, R0\n")
        file.write("DIV_OT  CMP R1, 0   ;provjera predznaka desnog\n")
        file.write("        JP_SGE DIV_LP\n")
        file.write("        ADD R2, 1, R2\n")
        file.write("        SUB R6, R1, R1\n")
        file.write("DIV_LP  CMP R1, R0\n")
        file.write("        JP_SGT DIV_SIG\n")
        file.write("        SUB R0, R1, R0\n")
        file.write("        ADD R6, 1, R6\n")
        file.write("        JP DIV_LP\n")
        file.write("DIV_SIG CMP R2, 1\n")
        file.write("        JP_NE DIV_RET\n")
        file.write("        MOVE %D 0, R2\n")
        file.write("        SUB R2, R6, R6\n")
        file.write("DIV_RET POP R2 ; obnavljanje konteksta R2\n")
        file.write("        POP R1 ; obnavljanje konteksta R1\n")
        file.write("        POP R0 ; obnavljanje konteksta R0\n")
        file.write("        RET\n\n")
        return
    

    @staticmethod
    def write_modulo_func(file):
        #Argumente treba pushati na stog prije poziva
        #A nakon poziva treba uvecati R7 za 8
        file.write("F_LAB_MOD PUSH R0 ; spremanje konteksta R0\n")
        file.write("        PUSH R1 ; spremanje konteksta R1\n")
        file.write("        LOAD R0, (R7+10)\n")
        file.write("        LOAD R1, (R7+0C)\n")
        file.write("        MOVE %D 0, R6\n")
        file.write("MOD_LP  CMP R0, 0\n")
        file.write("        JP_SLT MOD_RET\n")
        file.write("        SUB R0, R1, R0\n")
        file.write("        JP MOD_LP\n")
        file.write("MOD_RET ADD R0, R1, R6\n")
        file.write("        POP R1 ; obnavljanje konteksta R0\n")
        file.write("        POP R0 ; obnavljanje konteksta R1\n")
        file.write("        RET\n\n")
        return
        

