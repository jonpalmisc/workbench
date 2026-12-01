use std::collections::HashMap;

const INPUT: &str = include_str!("../../inputs/day_01.txt");

fn main() {
    let mut counts = HashMap::new();

    for line in INPUT.lines() {
        let num: i32 = line.parse().unwrap();
        counts.insert(num, counts.get(&num).copied().unwrap_or(0) + 1);
    }

    let mut sorted: Vec<_> = counts.iter().collect();
    sorted.sort_unstable_by_key(|&(_, v)| v);

    let part_2 = sorted[0].0 * sorted[1].0 * sorted[2].0;
    sorted.reverse(); // Initial sort is ascending.
    let part_1 = sorted[0].0 * sorted[1].0 * sorted[2].0;

    println!("Part 1: {}", part_1);
    println!("Part 2: {}", part_2);
}
