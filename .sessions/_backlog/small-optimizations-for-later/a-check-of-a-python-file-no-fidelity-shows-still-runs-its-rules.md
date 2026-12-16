# A check of a Python file no fidelity shows still runs its rules

Level 5, from card 33c0429ed024. In session graph-fixes only the discovery and specification stages are shown, so no shown fidelity checks a Python file; a check after editing one answers checked: [] but still reads the file and runs its rules, about 17% of each check. Skip the read and rules when no shown fidelity covers the file.
