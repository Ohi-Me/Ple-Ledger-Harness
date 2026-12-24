# Copyright 2026 PLE harness authors. Licensed under the Apache License, Version 2.0.
"""Entry point: serves the constraint-ledger harness over the PLE WebSocket protocol."""
import harness
import taskbridge

if __name__ == "__main__":
  taskbridge.run(harness.solve)
