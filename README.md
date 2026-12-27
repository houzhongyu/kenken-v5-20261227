# KenKen Blitz

[![KenKen Blitz](https://make.fun/badge/u-anhtan7d123-kenken-blitz-fastest-exact-solver-in-1db7f43b.svg)](https://make.fun/bounty/u-anhtan7d123-kenken-blitz-fastest-exact-solver-in-1db7f43b)
[![Live rank](https://make.fun/badge/u-anhtan7d123-kenken-blitz-fastest-exact-solver-in-1db7f43b/houzhongyu/kenken-v5-20261227/rank.svg)](https://make.fun/bounty/u-anhtan7d123-kenken-blitz-fastest-exact-solver-in-1db7f43b)
[![Reward](https://make.fun/badge/u-anhtan7d123-kenken-blitz-fastest-exact-solver-in-1db7f43b/houzhongyu/kenken-v5-20261227/reward.svg)](https://make.fun/bounty/u-anhtan7d123-kenken-blitz-fastest-exact-solver-in-1db7f43b)

A pure Python 3.13 solver for batches of uniquely solvable 4×4, 5×5 and 6×6 KenKen grids. It uses only the standard library on POSIX systems.

## Running a batch

Place one input file named `sample.in` in an otherwise empty directory named `input`. Run the following from the repository root.

```sh
mkdir -p output
MAKEFUN_INPUT_DIR=input MAKEFUN_OUTPUT_DIR=output python3.13 -P -s main.py
```

The result is `output/sample.out`. The default directories are `/input` and `/output`. The first line gives the puzzle count. Each puzzle starts with its size and then enough cage lines to cover the grid. Each line specifies a target, an operator for multi-cell cages, and zero-based row and column pairs. For example, `6 * 0 0 0 1` constrains the first two cells of the top row to have product six.

## How it works

The solver indexes ordered prefixes of cage fillings with base-six numbers. Each digit is one less than the corresponding cell value. An integer bit set holds every prefix for a given sum or product. Starting with one-digit prefixes, the solver builds the next level by shifting and combining blocks with a common target. A table for four or five positions also covers every shorter prefix. Smaller grids reserve the extra symbols in every row and column.

For a six-cell cage, the first five digits fix the sixth. This reduces the bit set from 46,656 positions to 7,776. On batches with cages of at most five cells, a four-position table suffices. For each possible last digit, the solver looks up the complementary sum or exact quotient and excludes equal digits on a shared row or column. The resulting six sets are disjoint because a prefix admits at most one completion. Their subset unions let the search filter the final cell with one lookup. To recover its digit after a choice, the solver finds the single-digit exclusion that removes the chosen prefix.

A separate geometry mask rules out equal digits only between cells on a common row or column. This preserves legitimate repeats in bent cages. For each two-cell cage the solver considers both orders and checks divisibility before allowing a quotient.

Cages start in order of increasing number of legal fillings. A tie after filtering favors a cage that has lost more alternatives. The search intersects a cage's mask with the available digits in each of its rows and columns. An empty intersection closes the branch. A single surviving bit forces a move. Otherwise the solver branches on the cage with the fewest remaining fillings. Each branch covers a complete cage, so reaching an empty work list certifies the full grid. Every successful branch overwrites all of its cells, allowing the output array to be shared across failed attempts.

## Verification

With the official kit extracted at `$KIT`, run

```sh
node "$KIT/cli/makefun.mjs" grade-local --kit "$KIT" --bot . --driver docker --json
```

Released under the MIT license.
