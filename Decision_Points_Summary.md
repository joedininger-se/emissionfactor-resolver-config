# Decision Points: Expected Behavior (Proposed vs Actual)

### Expected behavior (how decision points should work)

- **Decision points are defined on the calculation method**.
- **Decision points indicate which lifecycle components are required** (all / some / none).
- The system should **select multiple emission factors (EFs), one per required component**, then **combine** them to produce the total result.
- **Activity data must be separable per component** so it can be applied to the matching EF.

### Proposed solution (rejected)

- **Idea**: Split lifecycle options into separate decision-point items and allow **multi-select on a single emission factor** (e.g., one EF tagged with “Standard + Well-to-tank + T&D loss”).
- **Why it’s wrong**: It assumes the goal is to make **one EF cover multiple components**. The actual goal is to **select multiple EFs** based on what the calculation method requires.

### Actual solution (expected)

- If a lifecycle coverage profile includes **Standard**, **Well-to-tank**, **T&D loss**, then the correct setup is:
  - **EF #1**: Standard
  - **EF #2**: Well-to-tank
  - **EF #3**: T&D loss
  - **Total result**: combination of those EFs, based on the calculation method’s decision-point selection
- Decision points must support combinations like:
  - **all three**
  - **any two**
  - **any one**
  - **none**
  - Because this is what drives **which EFs the system should look for and apply**.

### Concrete example (simpler case)

- For stationary combustion lifecycle (**Tank-to-wheel** + **Well-to-tank**):
  - Do **not** look for **one EF** that matches both.
  - Select **one EF for Tank-to-wheel** and **one EF for Well-to-tank**.
  - **Split/apply activity data appropriately** to each EF.

