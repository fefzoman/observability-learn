PRAGMA foreign_keys = ON;
CREATE TABLE deliveries (
    key INTEGER PRIMARY KEY,
    amount INTEGER NOT NULL CHECK (amount > 0)
);
CREATE TABLE incoming (key INTEGER NOT NULL, amount INTEGER NOT NULL);
INSERT INTO incoming VALUES (1,1),(2,2),(3,3),(4,4),(5,5),(6,6),(7,7),(8,8),(9,9),(10,10),
                            (2,2),(4,4),(8,8);
CREATE TRIGGER reject_conflict BEFORE INSERT ON deliveries
WHEN EXISTS(SELECT 1 FROM deliveries WHERE key = NEW.key AND amount <> NEW.amount)
BEGIN
    SELECT RAISE(ABORT, 'conflicting retry');
END;
INSERT INTO deliveries SELECT key, amount FROM incoming WHERE true ON CONFLICT(key) DO NOTHING;
