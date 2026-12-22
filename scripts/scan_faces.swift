// Read 270x480 gray8 raw video from ffmpeg. Report zero-based candidate frames for visual review.
import Foundation
import Vision
import CoreGraphics

let width = 270, height = 480
let input = FileHandle.standardInput
let color = CGColorSpaceCreateDeviceGray()
let request = VNDetectFaceRectanglesRequest()
var frame = 0, flagged = 0
while true {
    let pixels = input.readData(ofLength: width * height)
    if pixels.isEmpty { break }
    guard pixels.count == width * height else { throw CocoaError(.fileReadCorruptFile) }
    try autoreleasepool {
        guard let data = CGDataProvider(data: pixels as CFData),
              let image = CGImage(width: width, height: height, bitsPerComponent: 8,
                  bitsPerPixel: 8, bytesPerRow: width, space: color,
                  bitmapInfo: CGBitmapInfo(rawValue: 0), provider: data, decode: nil,
                  shouldInterpolate: false, intent: .defaultIntent)
        else { throw CocoaError(.fileReadCorruptFile) }
        try VNImageRequestHandler(cgImage: image, options: [:]).perform([request])
        if let face = request.results?.max(by: { $0.confidence < $1.confidence }) {
            print(frame, face.confidence, face.boundingBox)
            flagged += 1
        }
    }
    frame += 1
}
guard frame > 0 else { throw CocoaError(.fileReadCorruptFile) }
print("FRAMES", frame, "FLAGS", flagged)
