# ============================================================
# COMPLEXITY ANALYZER
#
# Estimates time/space Big-O complexity from a student's
# submitted Python code using AST analysis (loop nesting depth,
# recursion patterns, sort calls, extra data structures).
#
# IMPORTANT HONESTY NOTE:
# General Big-O analysis is undecidable in the general case -
# this is a heuristic, not a formal proof. It handles the common
# patterns interview questions actually test (nested loops,
# simple/divide-and-conquer/exponential recursion, sorting) well,
# but can be wrong on unusual code (early exits that change
# average case, amortized analysis, generators, itertools tricks,
# etc). Treat the output as "a reasonable estimate to sanity-check
# your own analysis," not ground truth - and it says so in its
# own output.
# ============================================================

import ast


class _LoopDepthVisitor(ast.NodeVisitor):
    """Tracks the maximum nesting depth of for/while loops."""

    def __init__(self):
        self.max_depth = 0
        self.current_depth = 0
        self.triangular_pattern = False  # inner loop range depends on outer var

    def _enter_loop(self, node):
        self.current_depth += 1
        self.max_depth = max(self.max_depth, self.current_depth)

        # Heuristic: inner "for j in range(i)"-style loops where the
        # range call references a name (rather than a fixed bound)
        # still land in the same Big-O class as a full nested loop,
        # just noted separately since it's roughly half the work.
        if isinstance(node, ast.For) and isinstance(node.iter, ast.Call):
            if node.iter.args and isinstance(node.iter.args[0], ast.Name):
                if self.current_depth > 1:
                    self.triangular_pattern = True

        self.generic_visit(node)
        self.current_depth -= 1

    def visit_For(self, node):
        self._enter_loop(node)

    def visit_While(self, node):
        self._enter_loop(node)


class _RecursionVisitor(ast.NodeVisitor):
    """Detects whether functions call themselves, and how many times
    per function body (used to distinguish linear vs exponential
    recursion patterns)."""

    def __init__(self):
        self.function_self_calls = {}  # func_name -> count of self-calls found
        self.has_memoization = False

    def visit_FunctionDef(self, node):
        func_name = node.name
        call_count = 0

        for child in ast.walk(node):
            if isinstance(child, ast.Call) and isinstance(child.func, ast.Name):
                if child.func.id == func_name:
                    call_count += 1
            # crude memoization detection: dict-like cache lookups
            # (`if n in cache`, `cache[n] = ...`, `@lru_cache`)
            if isinstance(child, ast.Subscript) or isinstance(child, ast.Compare):
                self.has_memoization = self.has_memoization or self._looks_like_cache(child)

        for decorator in node.decorator_list:
            deco_name = getattr(decorator, "id", None) or getattr(decorator, "attr", None)
            if deco_name in ("lru_cache", "cache"):
                self.has_memoization = True

        if call_count > 0:
            self.function_self_calls[func_name] = call_count

        self.generic_visit(node)

    @staticmethod
    def _looks_like_cache(node) -> bool:
        source_repr = ast.dump(node).lower()
        return "cache" in source_repr or "memo" in source_repr


def _detect_sort_calls(tree) -> bool:
    for node in ast.walk(tree):
        if isinstance(node, ast.Call):
            if isinstance(node.func, ast.Name) and node.func.id == "sorted":
                return True
            if isinstance(node.func, ast.Attribute) and node.func.attr == "sort":
                return True
    return False


def _detect_extra_collections(tree) -> bool:
    """Rough check for building a new list/dict/set proportional to
    input size (extra O(n) space beyond the input itself). Covers
    both comprehensions/constructor calls and the common student
    pattern of `result = []` followed by `.append()` in a loop."""
    for node in ast.walk(tree):
        if isinstance(node, (ast.ListComp, ast.DictComp, ast.SetComp)):
            return True
        if isinstance(node, ast.Call) and isinstance(node.func, ast.Name):
            if node.func.id in ("list", "dict", "set") and node.args:
                return True
        if isinstance(node, ast.Assign):
            if isinstance(node.value, (ast.List, ast.Dict, ast.Set)):
                return True
    return False


def estimate_complexity(code: str) -> dict:
    """
    Returns {"time": str, "space": str, "notes": [str, ...]} with a
    heuristic Big-O estimate and the reasoning behind it.
    """
    try:
        tree = ast.parse(code)
    except SyntaxError as error:
        return {
            "time": "Unknown",
            "space": "Unknown",
            "notes": [f"Could not parse code for analysis: {error}"],
        }

    notes = []

    # --- Loop-based complexity ---
    loop_visitor = _LoopDepthVisitor()
    loop_visitor.visit(tree)
    loop_depth = loop_visitor.max_depth

    # --- Recursion-based complexity ---
    recursion_visitor = _RecursionVisitor()
    recursion_visitor.visit(tree)
    recursive_functions = recursion_visitor.function_self_calls

    has_sort = _detect_sort_calls(tree)
    has_extra_space = _detect_extra_collections(tree)

    time_estimate = "O(1)"
    space_estimate = "O(1) extra (excluding input)"

    # Recursion takes priority in the estimate since it usually
    # dominates loop-based complexity when both are present.
    if recursive_functions:
        max_self_calls = max(recursive_functions.values())
        if max_self_calls >= 2 and not recursion_visitor.has_memoization:
            time_estimate = "O(2^n) (exponential)"
            notes.append(
                "Detected a function calling itself more than once per invocation "
                "with no memoization/caching visible - this is the classic pattern "
                "behind exponential blowup (e.g. naive recursive Fibonacci). "
                "Adding memoization (a cache dict or @lru_cache) would likely bring "
                "this down to O(n)."
            )
            space_estimate = "O(n) (recursion call stack depth)"
        elif max_self_calls >= 2 and recursion_visitor.has_memoization:
            time_estimate = "O(n) (memoized recursion)"
            notes.append(
                "Detected multiple self-calls per invocation, but also detected "
                "what looks like memoization/caching - this typically reduces "
                "the complexity to linear since each subproblem is solved once."
            )
            space_estimate = "O(n) (cache + call stack)"
        else:
            time_estimate = "O(n) or O(log n) (single recursive call per invocation)"
            notes.append(
                "Detected a single self-call per invocation. If the input shrinks "
                "by a constant amount each call (e.g. n-1), this is O(n). If it "
                "shrinks by a factor (e.g. n//2), this is O(log n) - check which "
                "pattern your code uses to know which applies."
            )
            space_estimate = "O(n) or O(log n) (recursion call stack depth, matching the pattern above)"

    elif loop_depth >= 1:
        if loop_depth == 1:
            time_estimate = "O(n log n)" if has_sort else "O(n)"
        elif loop_depth == 2:
            time_estimate = "O(n^2)"
        elif loop_depth == 3:
            time_estimate = "O(n^3)"
        else:
            time_estimate = f"O(n^{loop_depth})"

        notes.append(f"Detected maximum loop nesting depth of {loop_depth}.")
        if loop_visitor.triangular_pattern:
            notes.append(
                "One inner loop's range depends on the outer loop variable "
                "(a triangular pattern) - still the same Big-O class as full "
                "nested loops, just roughly half the actual work."
            )
        if has_sort and loop_depth >= 1:
            notes.append(
                "A sort() / sorted() call was also detected; if it dominates "
                "(e.g. sorting inside the loop), the true complexity may be "
                "higher than shown here - review where the sort happens."
            )

    elif has_sort:
        time_estimate = "O(n log n)"
        notes.append("Detected a sorted()/.sort() call with no surrounding loops.")

    else:
        notes.append("No loops or recursion detected - code likely runs in constant time.")

    if has_extra_space and space_estimate == "O(1) extra (excluding input)":
        space_estimate = "O(n) extra (building a new list/dict/set proportional to input)"
        notes.append("Detected construction of a new collection (list/dict/set) that likely scales with input size.")

    notes.append(
        "This is a heuristic AST-based estimate, not a formal proof - "
        "unusual code (generators, itertools, early exits, amortized "
        "operations) can make the real complexity different from this."
    )

    return {"time": time_estimate, "space": space_estimate, "notes": notes}


def format_complexity_report(analysis: dict) -> str:
    lines = [
        "### Complexity Estimate",
        f"**Time Complexity:** {analysis['time']}",
        f"**Space Complexity:** {analysis['space']}",
        "",
        "**Reasoning:**",
    ]
    lines += [f"- {note}" for note in analysis["notes"]]
    return "\n".join(lines)
