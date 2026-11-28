#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Acribe Interpreter - نسخة مطورة
تدعم: المتغيرات، الطباعة، الشروط، الحلقات، الدوال، و GUI بسيط
"""

import sys
import re
import tkinter as tk
from tkinter import messagebox

class ReturnException(Exception):
    def __init__(self, value):
        self.value = value

class AcribeInterpreter:
    def __init__(self):
        self.global_vars = {}
        self.functions = {}
        self.gui_root = None

    def evaluate(self, expr, local_vars=None):
        if local_vars is None:
            local_vars = {}

        expr = expr.strip()

        # أرقام
        if re.match(r'^-?\d+(\.\d+)?$', expr):
            return float(expr) if '.' in expr else int(expr)

        # نصوص
        if (expr.startswith('"') and expr.endswith('"')) or (expr.startswith("'") and expr.endswith("'")):
            return expr[1:-1]

        # Boolean
        if expr == "True":
            return True
        if expr == "False":
            return False
        if expr == "None":
            return None

        # متغيرات (محلية أولاً ثم عامة)
        if expr in local_vars:
            return local_vars[expr]
        if expr in self.global_vars:
            return self.global_vars[expr]

        # استدعاء دالة
        func_match = re.match(r'^([a-zA-Z_][a-zA-Z0-9_]*)\((.*)\)$', expr)
        if func_match:
            func_name = func_match.group(1)
            args_str = func_match.group(2).strip()
            args = []
            if args_str:
                for arg in self.split_args(args_str):
                    args.append(self.evaluate(arg, local_vars))
            return self.call_function(func_name, args, local_vars)

        # عمليات مقارنة
        for op in ['==', '!=', '>=', '<=', '>', '<']:
            if op in expr:
                left, right = expr.split(op, 1)
                lval = self.evaluate(left.strip(), local_vars)
                rval = self.evaluate(right.strip(), local_vars)
                if op == '==': return lval == rval
                if op == '!=': return lval != rval
                if op == '>':  return lval > rval
                if op == '<':  return lval < rval
                if op == '>=': return lval >= rval
                if op == '<=': return lval <= rval

        # عمليات حسابية
        for op in ['+', '-', '*', '/']:
            if op in expr:
                parts = expr.split(op)
                if len(parts) >= 2:
                    left = op.join(parts[:-1])  # لدعم أكثر من عملية
                    right = parts[-1]
                    try:
                        lval = self.evaluate(left.strip(), local_vars)
                        rval = self.evaluate(right.strip(), local_vars)
                        if op == '+': return lval + rval
                        if op == '-': return lval - rval
                        if op == '*': return lval * rval
                        if op == '/': return lval / rval
                    except:
                        pass

        raise Exception(f"لا يمكن تقييم: {expr}")

    def split_args(self, args_str):
        args = []
        current = ""
        depth = 0
        in_string = False
        string_char = ""

        for char in args_str:
            if char in '"\'':
                if not in_string:
                    in_string = True
                    string_char = char
                elif char == string_char:
                    in_string = False
            elif not in_string:
                if char == '(':
                    depth += 1
                elif char == ')':
                    depth -= 1
                elif char == ',' and depth == 0:
                    args.append(current.strip())
                    current = ""
                    continue
            current += char
        if current.strip():
            args.append(current.strip())
        return args

    def call_function(self, name, args, local_vars):
        # دوال مدمجة
        if name == "print":
            print(*args)
            return None
        if name == "str":
            return str(args[0]) if args else ""
        if name == "int":
            return int(args[0]) if args else 0
        if name == "len":
            return len(args[0]) if args else 0

        # دوال GUI المدمجة
        if name == "window":
            title = args[0] if args else "Acribe Window"
            self.gui_root = tk.Tk()
            self.gui_root.title(str(title))
            self.gui_root.geometry("400x300")
            return self.gui_root

        if name == "label":
            if not self.gui_root:
                raise Exception("يجب إنشاء نافذة أولاً باستخدام window()")
            text = args[0] if args else ""
            lbl = tk.Label(self.gui_root, text=str(text), font=("Arial", 12))
            lbl.pack(pady=10)
            return lbl

        if name == "button":
            if not self.gui_root:
                raise Exception("يجب إنشاء نافذة أولاً باستخدام window()")
            text = args[0] if len(args) > 0 else "Button"
            btn = tk.Button(self.gui_root, text=str(text))
            btn.pack(pady=5)
            return btn

        if name == "show":
            if self.gui_root:
                self.gui_root.mainloop()
            return None

        if name == "message":
            title = args[0] if len(args) > 0 else "رسالة"
            text = args[1] if len(args) > 1 else ""
            messagebox.showinfo(str(title), str(text))
            return None

        # دالة معرفة من المستخدم
        if name in self.functions:
            func = self.functions[name]
            func_locals = {}
            for i, param in enumerate(func['params']):
                if i < len(args):
                    func_locals[param] = args[i]
            
            try:
                self.execute_block(func['body'], func_locals)
            except ReturnException as e:
                return e.value
            return None

        raise Exception(f"الدالة غير معرفة: {name}")

    def execute_block(self, lines, local_vars=None):
        if local_vars is None:
            local_vars = {}

        i = 0
        while i < len(lines):
            line = lines[i]
            stripped = line.strip()

            if not stripped or stripped.startswith('#'):
                i += 1
                continue

            # return
            if stripped.startswith("return "):
                value = self.evaluate(stripped[7:], local_vars)
                raise ReturnException(value)
            if stripped == "return":
                raise ReturnException(None)

            # def
            if stripped.startswith("def "):
                match = re.match(r'def\s+([a-zA-Z_][a-zA-Z0-9_]*)\((.*?)\):', stripped)
                if match:
                    func_name = match.group(1)
                    params = [p.strip() for p in match.group(2).split(',') if p.strip()]
                    body, i = self.get_indented_block(lines, i)
                    self.functions[func_name] = {'params': params, 'body': body}
                i += 1
                continue

            # while
            if stripped.startswith("while "):
                condition = stripped[6:].rstrip(':').strip()
                body, next_i = self.get_indented_block(lines, i)
                while self.evaluate(condition, local_vars):
                    self.execute_block(body, local_vars)
                i = next_i
                continue

            # for (بسيط: for i = 0 to 10)
            if stripped.startswith("for "):
                # صيغة: for i = 0 to 10:
                match = re.match(r'for\s+([a-zA-Z_][a-zA-Z0-9_]*)\s*=\s*(.+?)\s+to\s+(.+):', stripped)
                if match:
                    var_name = match.group(1)
                    start = int(self.evaluate(match.group(2), local_vars))
                    end = int(self.evaluate(match.group(3), local_vars))
                    body, next_i = self.get_indented_block(lines, i)
                    for val in range(start, end + 1):
                        local_vars[var_name] = val
                        self.execute_block(body, local_vars)
                    i = next_i
                    continue

            # if
            if stripped.startswith("if "):
                condition = stripped[3:].rstrip(':').strip()
                body, next_i = self.get_indented_block(lines, i)
                if self.evaluate(condition, local_vars):
                    self.execute_block(body, local_vars)
                i = next_i
                continue

            # تعيين متغير
            if '=' in stripped and not any(op in stripped for op in ['==', '!=', '>=', '<=']):
                var, expr = stripped.split('=', 1)
                var = var.strip()
                value = self.evaluate(expr.strip(), local_vars)
                if var in local_vars or local_vars is not self.global_vars:
                    local_vars[var] = value
                else:
                    self.global_vars[var] = value
                i += 1
                continue

            # استدعاء دالة أو تعبير
            try:
                self.evaluate(stripped, local_vars)
            except Exception as e:
                print(f"خطأ في السطر: {stripped} → {e}")

            i += 1

    def get_indented_block(self, lines, start_index):
        """يرجع جسم الكتلة بناءً على المسافات البادئة"""
        if start_index + 1 >= len(lines):
            return [], start_index + 1

        # نأخذ المسافة البادئة لأول سطر بعد التعليمة
        first_line = lines[start_index + 1]
        indent_match = re.match(r'^(\s*)', first_line)
        base_indent = len(indent_match.group(1)) if indent_match else 0

        if base_indent == 0:
            return [], start_index + 1

        body = []
        i = start_index + 1
        while i < len(lines):
            line = lines[i]
            if line.strip() == "":
                body.append(line)
                i += 1
                continue
            current_indent = len(re.match(r'^(\s*)', line).group(1))
            if current_indent < base_indent:
                break
            body.append(line)
            i += 1

        return body, i

    def run_file(self, filename):
        try:
            with open(filename, 'r', encoding='utf-8') as f:
                lines = f.readlines()
            self.execute_block(lines, self.global_vars)
        except FileNotFoundError:
            print(f"الملف غير موجود: {filename}")
        except Exception as e:
            print(f"خطأ أثناء التنفيذ: {e}")

def main():
    if len(sys.argv) < 2:
        print("الاستخدام: python acribe.py file.ac")
        sys.exit(1)

    interpreter = AcribeInterpreter()
    interpreter.run_file(sys.argv[1])

if __name__ == "__main__":
    main()