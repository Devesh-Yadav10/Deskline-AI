-- Synthetic fixtures exclusively. Local demo credentials, not production secrets.
CREATE TABLE employees (
    employee_id TEXT PRIMARY KEY CHECK (employee_id ~ '^E[0-9]+$'),
    display_name TEXT NOT NULL,
    email TEXT NOT NULL,
    annual_leave_remaining INTEGER NOT NULL CHECK (annual_leave_remaining >= 0),
    sick_leave_remaining INTEGER NOT NULL CHECK (sick_leave_remaining >= 0)
);
INSERT INTO employees VALUES
    ('E101', 'Alex Example', 'alex@example.invalid', 7, 3),
    ('E102', 'Morgan Example', 'morgan@example.invalid', 12, 5),
    ('E103', 'Casey Example', 'casey@example.invalid', 4, 2);
CREATE TABLE tickets (
    id BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    employee_id TEXT NOT NULL REFERENCES employees(employee_id),
    category TEXT NOT NULL CHECK (category IN ('HR','IT')),
    summary TEXT NOT NULL CHECK (length(summary) BETWEEN 1 AND 240),
    status TEXT NOT NULL DEFAULT 'open',
    created_at TIMESTAMPTZ NOT NULL DEFAULT now()
);
CREATE ROLE helpdesk LOGIN PASSWORD 'demo_helpdesk_password';
REVOKE ALL ON employees, tickets FROM PUBLIC;
GRANT SELECT (employee_id, annual_leave_remaining, sick_leave_remaining) ON employees TO helpdesk;
GRANT INSERT (employee_id, category, summary), SELECT (id) ON tickets TO helpdesk;
GRANT USAGE, SELECT ON SEQUENCE tickets_id_seq TO helpdesk;
