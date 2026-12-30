import Foundation
import BrightonEngine
#if canImport(Glibc)
import Glibc
#elseif canImport(ucrt)
import ucrt
#endif

guard (5...7).contains(CommandLine.arguments.count) else {
    fputs("usage: BrightonIOSPrep components ios-tools output cydia-stage [iPod4,1|iPad1,1|iPod3,1 [disk-gib]]\n", stderr)
    exit(2)
}
let identifier = CommandLine.arguments.count >= 6 ? CommandLine.arguments[5] : BrightonDevice.iPodTouch4.identifier
guard let device = BrightonDevice.all.first(where: { $0.identifier == identifier }) else {
    fputs("unknown device \(identifier)\n", stderr)
    exit(2)
}
let diskGiB: UInt64?
if CommandLine.arguments.count == 7 {
    guard let parsed = UInt64(CommandLine.arguments[6]), (1...16).contains(parsed) else {
        fputs("disk size must be an integer from 1 to 16 GiB\n", stderr)
        exit(2)
    }
    diskGiB = parsed
} else {
    diskGiB = nil
}
do {
    let options = try diskGiB.map { try BrightonDiskOptions(bytes: $0 << 30, flags: BrightonDiskOptions.all) }
    try BrightonIOSPreparation.prepare(
        components: URL(fileURLWithPath: CommandLine.arguments[1]),
        resources: URL(fileURLWithPath: CommandLine.arguments[2]),
        output: URL(fileURLWithPath: CommandLine.arguments[3]),
        cydia: URL(fileURLWithPath: CommandLine.arguments[4]),
        options: options, device: device)
} catch {
    fputs("ios preparation failed: \(error)\n", stderr)
    exit(1)
}
