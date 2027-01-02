// Same cartridge and interleaved two-pad stream as tests/core_host.c.
// No device shortcuts. Keep the accelerator's full audio and video output.
use lemurs_nes_accelerator::Machine;
use std::{env, fs, hint::black_box};

unsafe extern "C" {
    fn measure(colors: *const u8, banks: *const u8, n: usize, hash: u32) -> u32;
}

fn main() {
    let mut args = env::args().skip(1).peekable();
    if args.peek().is_some_and(|s| s == "--native-video") {
        args.next();
    }
    let rom = fs::read(args.next().expect("cartridge")).unwrap();
    let inputs = fs::read(args.next().expect("two-pad input file")).unwrap();
    assert!(!inputs.is_empty() && inputs.len() % 2 == 0);
    let probe = match args.next().as_deref() {
        Some("--accuracycoin") => Some(0x400..0x499),
        Some("--mapperel") => Some(0x15..0x21),
        Some("--vrctest") => Some(0x80..0x89),
        None => None,
        Some(other) => panic!("unknown option {other}"),
    };
    assert!(args.next().is_none());
    eprintln!("core Lemurs {}", env!("LEMURS_COMMIT"));
    // true selects event-driven execution. The constructor enables both
    // controllers and the native 48 kHz PCM stream.
    let mut machine = Machine::load_with_audio(&rom, true).unwrap();
    let frames = inputs.len() / 2;
    let (mut samples, mut video) = (0, 0);
    for pair in inputs.chunks_exact(2) {
        let f = machine.run_frame([pair[0], pair[1]]).unwrap();
        assert_eq!(f.colors.len(), 256 * 240);
        assert_eq!(f.emphasis.len(), 256 * 240);
        // SAFETY: both planes contain 61,440 bytes and are borrowed only
        // for this call. The C renderer copies rows into its own buffers.
        video = unsafe {
            measure(f.colors.as_ptr(), f.emphasis.as_ptr(), f.emphasis.len(), video)
        };
        samples += black_box(f.audio).len();
    }
    if let Some(range) = probe {
        let mut results = String::new();
        for byte in &machine.ram()[range] {
            use std::fmt::Write;
            write!(results, "{byte:02x}").unwrap();
        }
        println!(r#"{{"frames":{frames},"results":"{results}"}}"#);
    } else {
        println!(r#"{{"frames":{frames},"samples":{samples},"video":{video},"width":256,"height":240}}"#);
    }
}
