import pandas as pd

CELLS = """
SELECT l.name AS lab, c.label AS cell, c.chemistry, c.maker, c.rated_capacity_ah AS rated_ah,
       count(cy.id) AS cycles
FROM cell c
JOIN lab l ON l.id = c.lab_id
LEFT JOIN protocol p ON p.cell_id = c.id
LEFT JOIN cycle cy ON cy.protocol_id = p.id
GROUP BY l.name, c.id
ORDER BY l.name, c.label
"""

CAPACITY = """
SELECT l.name AS lab, c.label AS cell, c.chemistry, c.rated_capacity_ah AS rated_ah,
       cy.cycle_no, m.value AS capacity_ah
FROM measurement m
JOIN cycle cy ON cy.id = m.cycle_id
JOIN protocol p ON p.id = cy.protocol_id
JOIN cell c ON c.id = p.cell_id
JOIN lab l ON l.id = c.lab_id
WHERE m.quantity = 'capacity'
  AND (%(lab)s::text IS NULL OR l.name = %(lab)s)
  AND (%(chemistry)s::text IS NULL OR c.chemistry = %(chemistry)s)
ORDER BY l.name, c.label, cy.cycle_no
"""


def _frame(conn, sql, params=None):
    cur = conn.execute(sql, params or {})
    return pd.DataFrame(cur.fetchall(), columns=[d.name for d in cur.description])


def cells(conn):
    """One row per cell: lab, chemistry, rating, number of stored cycles."""
    return _frame(conn, CELLS)


def capacity(conn, lab=None, chemistry=None):
    """One row per cycle: capacity in Ah and retention (capacity / rated capacity)."""
    df = _frame(conn, CAPACITY, {"lab": lab, "chemistry": chemistry})
    df["rated_ah"] = pd.to_numeric(df["rated_ah"])
    df["retention"] = df["capacity_ah"] / df["rated_ah"]
    return df
