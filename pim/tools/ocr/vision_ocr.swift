// pim/tools/ocr/vision_ocr.swift -- macOS Vision as an INDEPENDENT reading
// of a page image.
//
// ORIGIN: copied from stretch/tools/vision_ocr.swift (the Stretch MCP
// listing reader; method in stretch/tools/README_vision.md) and adapted
// for ICOT documents, 2026-12-07:
//   - recognitionLanguages defaults to ja-JP + en-US (ICOT TR/TM are
//     mostly Japanese with English and code); --lang overrides;
//   - --boxes is the default output (width and height are kept, as the
//     Stretch prose pages did); --noboxes gives the 4-column form;
//   - --supported prints the languages this macOS's Vision recognises;
//   - several images per call (one process, one model load), each
//     preceded by a "#FILE <path>" line, to cut start-up cost in a batch.
//
//   swiftc -O -o vision_ocr vision_ocr.swift
//   ./vision_ocr page.png      # y TAB x TAB confidence TAB text TAB w TAB h
//
// usesLanguageCorrection is OFF and must stay off: language correction
// invents plausible words, which is the error a second reading exists to
// catch.  Pass --correct only to demonstrate how much worse it gets.
// Coordinates are normalised, y measured from the top of the page, so a
// sort gives reading order.
import Foundation
import Vision
import AppKit

let args = CommandLine.arguments
let correct = args.contains("--correct")
let fast = args.contains("--fast")
let boxes = !args.contains("--noboxes")
var langs = ["ja-JP", "en-US"]
var files: [String] = []
var i = 1
while i < args.count {
    let a = args[i]
    if a == "--lang", i + 1 < args.count { langs = args[i + 1].split(separator: ",").map(String.init); i += 2; continue }
    if !a.hasPrefix("--") { files.append(a) }
    i += 1
}

func makeRequest() -> VNRecognizeTextRequest {
    let req = VNRecognizeTextRequest()
    req.recognitionLevel = fast ? .fast : .accurate
    req.usesLanguageCorrection = correct     // OFF by default
    req.recognitionLanguages = langs
    req.minimumTextHeight = 0.0
    return req
}

if args.contains("--supported") {
    let s = (try? makeRequest().supportedRecognitionLanguages()) ?? []
    print(s.joined(separator: " "))
    exit(0)
}
if files.isEmpty {
    FileHandle.standardError.write("usage: vision_ocr [--lang ja-JP,en-US] [--correct] [--fast] [--noboxes] img...\n".data(using:.utf8)!)
    exit(2)
}
var status: Int32 = 0
for f in files {
    if files.count > 1 { print("#FILE \(f)") }
    guard let img = NSImage(contentsOfFile: f),
          let cg = img.cgImage(forProposedRect: nil, context: nil, hints: nil) else {
        FileHandle.standardError.write("cannot open image \(f)\n".data(using:.utf8)!); status = 1; continue
    }
    let req = makeRequest()
    let handler = VNImageRequestHandler(cgImage: cg, options: [:])
    do { try handler.perform([req]) } catch {
        FileHandle.standardError.write("perform failed \(f): \(error)\n".data(using:.utf8)!); status = 1; continue
    }
    var lines: [(Double, Double, Float, String, Double, Double)] = []
    for o in req.results ?? [] {
        guard let c = o.topCandidates(1).first else { continue }
        let bb = o.boundingBox
        let t = c.string.replacingOccurrences(of: "\t", with: " ")
        lines.append((1.0 - Double(bb.origin.y) - Double(bb.size.height),
                      Double(bb.origin.x), c.confidence, t,
                      Double(bb.size.width), Double(bb.size.height)))
    }
    lines.sort { $0.0 == $1.0 ? $0.1 < $1.1 : $0.0 < $1.0 }
    for l in lines {
        if boxes {
            print(String(format:"%.4f\t%.4f\t%.3f\t%@\t%.4f\t%.4f", l.0, l.1, l.2, l.3, l.4, l.5))
        } else {
            print(String(format:"%.4f\t%.4f\t%.3f\t%@", l.0, l.1, l.2, l.3))
        }
    }
}
exit(status)
