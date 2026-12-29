import Foundation
import Vision
import ImageIO

let url = URL(fileURLWithPath: CommandLine.arguments[1])
guard let src = CGImageSourceCreateWithURL(url as CFURL, nil),
      let img = CGImageSourceCreateImageAtIndex(src, 0, nil) else { exit(2) }
let req = VNRecognizeTextRequest()
req.recognitionLevel = .accurate
req.usesLanguageCorrection = false
req.recognitionLanguages = Array(CommandLine.arguments.dropFirst(2))
let w = CGFloat(img.width), h = CGFloat(img.height)
func rect(_ b: CGRect) -> [Int] {
    return [Int(b.minX*w), Int((1-b.maxY)*h), Int(ceil(b.maxX*w)), Int(ceil((1-b.minY)*h))]
}
var rows = [[String:Any]]()
do {
    try VNImageRequestHandler(cgImage: img, options: [:]).perform([req])
    let regex = try NSRegularExpression(pattern: #"\S+"#)
    for obs in req.results ?? [] {
        guard let best = obs.topCandidates(1).first else {continue}
        let s = best.string
        var words = [[String:Any]]()
        for match in regex.matches(in:s,range:NSRange(s.startIndex..., in:s)) {
            guard let span = Range(match.range,in:s), let box = try best.boundingBox(for:span) else {continue}
            words.append(["text":String(s[span]),"box":rect(box.boundingBox)])
        }
        rows.append(["text":s,"box":rect(obs.boundingBox),"confidence":best.confidence,"words":words])
    }
    FileHandle.standardOutput.write(try JSONSerialization.data(withJSONObject:rows))
} catch {
    FileHandle.standardError.write(Data("\(error)\n".utf8))
    exit(1)
}
