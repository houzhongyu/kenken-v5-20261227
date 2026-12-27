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

Each possible ordered filling of a cage gets a bit. The index of that bit is a base-six number whose digits are the cell values minus one. Smaller grids reserve the extra symbols in every row and column, so all three sizes can share tables. Adding the last cell to a partial sum or product becomes a block shift. The batch shares one set of filters. A short cage uses the low bits of a wider filter, since adding high positions leaves the low base-six digits unchanged. A byte table converts each selected bit index directly into the symbol for each position.

A separate geometry mask rules out equal digits only between cells on a common row or column. This preserves legitimate repeats in bent cages. For each two-cell cage the solver considers both orders and checks divisibility before allowing a quotient.

Cages start in order of increasing number of legal fillings. A tie after filtering favors a cage that has lost more alternatives. The search intersects a cage's mask with the available digits in each of its rows and columns. An empty intersection closes the branch. A single surviving bit forces a move. Otherwise the solver branches on the cage with the fewest remaining fillings. Each branch covers a complete cage, so reaching an empty work list certifies the full grid. Every successful branch overwrites all of its cells, allowing the output array to be shared across failed attempts.

## Verification

With the official kit extracted at `$KIT`, run

```sh
node "$KIT/cli/makefun.mjs" grade-local --kit "$KIT" --bot . --driver docker --json
```

Released under the MIT license.
