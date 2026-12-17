# Helper E (Astra 6.2 high, web search, read-only): measured responses of fly leg sensors, for a leg-sense input
Read runs/orchestra/r6/common.md first. Owner decision 2026-12-08 (D-FLY-7 A): "add leg touch and leg position
sensing: each simulated leg's joint angle, joint speed and ground contact drives the matching sensor cells, using
published response curves; where only calcium was measured, the firing-rate scale is borrowed from the closest
measured sensor and labelled 'borrowed'".
1. Sensor classes in the MaleCNS leg nerves: list the annotated leg sensory types and their subclass labels from
   runs/brain-feeding/native-controller-pilot/malecns-v1.0/body-annotations-male-cns-v1.0-minconf-0.5.feather
   (superclass vnc_sensory; columns type, subclass, entryNerve, somaSide, somaNeuromere). Group them into: claw
   (femur-tibia position), hook (FeTi movement direction), club (vibration/bidirectional movement), hair plates,
   campaniform sensilla (load/strain), tactile bristles, taste, other. Use MANC/Marin et al. 2024 and Lee/Tuthill
   naming. Give counts per class per leg per side; which classes connect (directly or via 1 interneuron) onto
   AN04B003 and AN03A008 (top inputs).
2. For each class, the measured encoding: input variable, curve shape, numbers, with paper + figure: e.g. Mamiya et
   al. 2018 Nat Neurosci (claw/hook/club calcium tuning to FeTi angle, velocity), Mamiya et al. 2023 Neuron
   (central processing), Dallmann et al. 2025 Nature (in walking flies), Chockley/Tuthill campaniform papers,
   Zill (insect campaniform spikes/s), Tuthill & Wilson 2016 (tactile bristles, spikes/s, electrophys). Separate
   spikes/s measurements from calcium. For walking: is the response suppressed or gated during active movement?
3. Propose, per class, the exact formula from the simulated variable (joint angle in rad, angular velocity, contact
   force) to spikes/s, with resting rate and max rate, each number labelled MEASURED (cite) or BORROWED (from what).
   Keep it minimal: the classes that feed AN04B003/AN03A008 first.
FINAL message: the full report (<= 1300 words, tables). Mark unverified items.
