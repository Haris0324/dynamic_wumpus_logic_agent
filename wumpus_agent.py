import streamlit as st
import random
import itertools
import pandas as pd
# --- LOGIC ENGINE: RESOLUTION REFUTATION ---
class WumpusKB:
    def __init__(self):
        self.clauses = []  # Knowledge Base in CNF
    def tell(self, clause):
        """Add a clause (list of literals) to the KB."""
        if clause not in self.clauses:
            self.clauses.append(sorted(list(set(clause))))
    def resolve(self, ci, cj):
        """Standard resolution rule: returns all possible new clauses."""
        resolvents = []
        for di in ci:
            for dj in cj:
                if di == f"~{dj}" or dj == f"~{di}":
                    new_clause = set(ci) | set(cj)
                    new_clause.remove(di)
                    new_clause.remove(dj)
                    resolvents.append(list(new_clause))
        return resolvents
    def ask_if_safe(self, r, c):
        """
        Proves that cell (r,c) is safe: (~P_r_c AND ~W_r_c)
        Returns (is_safe, steps_taken)
        """
        steps = 0
        # We need to prove both No Pit and No Wumpus
        for literal in [f"P_{r}_{c}", f"W_{r}_{c}"]:
            # To prove ~Literal, we add Literal to KB and look for contradiction []
            clauses = list(self.clauses) + [[literal]]
            new = set()
            while True:
                pairs = list(itertools.combinations(range(len(clauses)), 2))
                for (i, j) in pairs:
                    res = self.resolve(clauses[i], clauses[j])
                    steps += 1
                    if [] in res: # Contradiction found!
                        break 
                    for r_clause in res:
                        new.add(tuple(sorted(r_clause)))
                else:
                    # Check if we can add any new clauses
                    new_clauses_list = [list(n) for n in new if list(n) not in clauses]
                    if not new_clauses_list or steps > 500: # Limit for performance
                        return False, steps
                    clauses.extend(new_clauses_list)
                    continue
                break
        return True, steps
# WEB UI & GAME LOGIC 
st.set_page_config(page_title="Wumpus Logic Agent", layout="wide")
# Initialize Session State
if 'initialized' not in st.session_state:
    st.session_state.rows, st.session_state.cols = 4, 4
    st.session_state.agent_pos = (0, 0)
    st.session_state.visited = {(0, 0)}
    st.session_state.pits = [(random.randint(0, 3), random.randint(1, 3)) for _ in range(2)]
    st.session_state.wumpus = (random.randint(1, 3), random.randint(0, 3))
    st.session_state.kb = WumpusKB()
    st.session_state.inference_steps = 0
    st.session_state.msg = "Welcome! Use logic to find the safe path."
    st.session_state.initialized = True
def get_percepts(pos):
    r, c = pos
    percepts = []
    # Check for Breeze
    for pr, pc in st.session_state.pits:
        if abs(r - pr) + abs(c - pc) == 1:
            percepts.append("Breeze")
            break
    # Check for Stench
    wr, wc = st.session_state.wumpus
    if abs(r - wr) + abs(c - wc) == 1:
        percepts.append("Stench")
    return percepts
#  APP LAYOUT 
st.title("🏹 Dynamic Wumpus Logic Agent")
st.sidebar.header("Agent Controls")
if st.sidebar.button("Reset Game"):
    del st.session_state['initialized']
    st.rerun()
# Metrics Dashboard
col1, col2, col3 = st.columns(3)
active_percepts = get_percepts(st.session_state.agent_pos)
col1.metric("Current Location", str(st.session_state.agent_pos))
col2.metric("Active Percepts", ", ".join(active_percepts) if active_percepts else "None")
col3.metric("Inference Steps", st.session_state.inference_steps)
# Grid Visualization
grid = []
for r in range(st.session_state.rows):
    row_data = []
    for c in range(st.session_state.cols):
        char = "⬜" # Unknown
        if (r, c) == st.session_state.agent_pos: char = "🤖"
        elif (r, c) in st.session_state.visited: char = "🟩"
        elif (r, c) == st.session_state.wumpus and (r, c) in st.session_state.visited: char = "👹"
        row_data.append(char)
    grid.append(row_data)
st.table(pd.DataFrame(grid))
# Movement & Logic Execution
st.write("### Choose Next Move")
adj = [("Up", (-1, 0)), ("Down", (1, 0)), ("Left", (0, -1)), ("Right", (0, 1))]
btn_cols = st.columns(4)
for i, (label, move) in enumerate(adj):
    if btn_cols[i].button(label):
        new_r = st.session_state.agent_pos[0] + move[0]
        new_c = st.session_state.agent_pos[1] + move[1]
        if 0 <= new_r < st.session_state.rows and 0 <= new_c < st.session_state.cols:
            # 1. TELL the KB about current percepts
            curr_r, curr_c = st.session_state.agent_pos
            if "Breeze" not in active_percepts:
                st.session_state.kb.tell([f"~P_{new_r}_{new_c}"]) # Simple implication
            # 2. ASK the KB if target is safe
            is_safe, steps = st.session_state.kb.ask_if_safe(new_r, new_c)
            st.session_state.inference_steps += steps
            # 3. Perform Move
            st.session_state.agent_pos = (new_r, new_c)
            st.session_state.visited.add((new_r, new_c))
            if (new_r, new_c) in st.session_state.pits or (new_r, new_c) == st.session_state.wumpus:
                st.error("GAME OVER! You fell into a hazard.")
            else:
                st.success(f"Moved to ({new_r}, {new_c}). Logic check: {'Verified Safe' if is_safe else 'Risk Taken'}")
            st.rerun()