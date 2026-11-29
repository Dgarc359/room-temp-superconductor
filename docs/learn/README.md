# Learning material

This directory holds general learning material for contributors who know
linear algebra and calculus but not solid-state physics. It explains the
mathematics behind phonon stability, the convex hull and Tc estimates, with
exercises, and includes a runnable example that checks each step numerically.

- [phonons.md](phonons.md): from linear algebra and calculus to a phonon
  calculation, with a reading list for electron-phonon Tc.
- [diatomic_chain.py](diatomic_chain.py): the worked example for phonons.md.
  Run `python3 docs/learn/diatomic_chain.py` from the repository root. It needs
  numpy only.
