# clippy-tracing

[![Crates.io](https://img.shields.io/crates/v/clippy-tracing)](https://crates.io/crates/clippy-tracing)
[![Deps.rs Crate Dependencies (latest)](https://img.shields.io/deps-rs/clippy-tracing/latest)](https://crates.io/crates/clippy-tracing/dependencies)
[![CI](https://github.com/JonathanWoollett-Light/clippy-tracing/actions/workflows/ci.yml/badge.svg)](https://github.com/JonathanWoollett-Light/clippy-tracing/actions/workflows/ci.yml)
[![MSRV](https://img.shields.io/crates/msrv/clippy-tracing)](https://crates.io/crates/clippy-tracing)

> This is a rough tool.

A tool to add, remove and check for
[`tracing::instrument`](https://docs.rs/tracing/latest/tracing/attr.instrument.html)
in large projects where it is infeasible to manually add it to thousands of functions.

## Installation

```bash
cargo install clippy-tracing
```

## Usage

*This is tested in the [`readme()` integration test](clippy-tracing/tests/integration_tests.rs).*

```rust
fn main() {
    println!("Hello World!");
}
fn add(lhs: i32, rhs: i32) -> i32 {
    lhs + rhs
}
#[cfg(tests)]
mod tests {
    fn sub(lhs: i32, rhs: i32) -> i32 {
        lhs - rhs
    }
    #[test]
    fn test_one() {
        assert_eq!(add(1,1), sub(2, 1));
    }
}
```

```bash
clippy-tracing --action check # Missing instrumentation at {path}:9:4.\n
echo $? # 2
clippy-tracing --action fix
echo $? # 0
```

```rust
#[tracing::instrument(level = "trace", skip())]
fn main() {
    println!("Hello World!");
}
#[tracing::instrument(level = "trace", skip(lhs, rhs))]
fn add(lhs: i32, rhs: i32) -> i32 {
    lhs + rhs
}
#[cfg(tests)]
mod tests {
    #[tracing::instrument(level = "trace", skip(lhs, rhs))]
    fn sub(lhs: i32, rhs: i32) -> i32 {
        lhs - rhs
    }
    #[test]
    fn test_one() {
        assert_eq!(add(1,1), sub(2, 1));
    }
}
```

```bash
clippy-tracing --action check
echo $? # 0
clippy-tracing --action strip
echo $? # 0
```

```rust
fn main() {
    println!("Hello World!");
}
fn add(lhs: i32, rhs: i32) -> i32 {
    lhs + rhs
}
#[cfg(tests)]
mod tests {
    fn sub(lhs: i32, rhs: i32) -> i32 {
        lhs - rhs
    }
    #[test]
    fn test_one() {
        assert_eq!(add(1,1), sub(2, 1));
    }
}
```

## `log`

Supports [`log_instrument`](https://github.com/JonathanWoollett-Light/log-instrument) when compiled with the `log` feature.
