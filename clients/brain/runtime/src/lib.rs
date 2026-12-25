//! Pure, in-memory operations shared by the Python adapter and the review CLI.
pub mod instant;

/// Energy of every fourth sample in the first 100 ms of 24 kHz mono PCM16LE.
/// Keep threshold comparison in the caller so either engine rounds identically.
pub fn voice_energy(pcm: &[u8]) -> (u64, usize) {
    pcm.chunks_exact(2)
        .take(2400)
        .step_by(4)
        .fold((0, 0), |(sum, n), pair| {
            let sample = i64::from(i16::from_le_bytes([pair[0], pair[1]]));
            (sum + (sample * sample) as u64, n + 1)
        })
}

#[test]
fn energy_discards_partial_samples_and_caps_the_window() {
    assert_eq!(voice_energy(&[7]), (0, 0));
    assert_eq!(voice_energy(&[0, 128, 1]), (1 << 30, 1));
    assert_eq!(voice_energy(&[255; 6000]), (600, 600));
}
#[cfg(feature = "python")]
mod python;
pub mod recognize;
pub mod resolve;
pub mod review;
pub mod stream;

use glide_gate::Command as GateCommand;
use serde_json::{Map, Value};

/// Project only the fields the deterministic gate reads.
fn gate_command(verb: &str, args: &Map<String, Value>) -> GateCommand {
    GateCommand {
        verb: verb.into(),
        key: args.get("key").and_then(Value::as_str).map(String::from),
        keys: args
            .get("keys")
            .and_then(Value::as_array)
            .map(|v| v.iter().filter_map(Value::as_str).map(String::from).collect()),
        text: args.get("text").and_then(Value::as_str).map(String::from),
        modifier: args.get("modifier").and_then(Value::as_bool),
    }
}
