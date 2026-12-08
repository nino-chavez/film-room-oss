// Film Room Vision native person/pose probe.
//
// This is a shadow prototype for Decision 0042. It consumes still frames and
// emits Film Room's detector-neutral observation schema. It does not contain a
// volleyball detector and is not used by production analysis yet.

#import <CoreGraphics/CoreGraphics.h>
#import <Foundation/Foundation.h>
#import <ImageIO/ImageIO.h>
#import <Vision/Vision.h>

static NSDictionary *TopLeftBox(CGRect rect, VNConfidence confidence) {
    // Vision normalizes coordinates with a bottom-left origin. Film Room's
    // public contract uses the browser/image convention: top-left origin.
    return @{
        @"x": @(rect.origin.x),
        @"y": @(1.0 - rect.origin.y - rect.size.height),
        @"width": @(rect.size.width),
        @"height": @(rect.size.height),
        @"confidence": @(confidence),
    };
}

static NSDictionary *TopLeftJoint(VNRecognizedPoint *point) {
    return @{
        @"x": @(point.location.x),
        @"y": @(1.0 - point.location.y),
        @"confidence": @(point.confidence),
    };
}

static NSString *CanonicalJointName(
    VNHumanBodyPoseObservationJointName name
) {
    static NSDictionary<NSString *, NSString *> *names;
    static dispatch_once_t onceToken;
    dispatch_once(&onceToken, ^{
        names = @{
            VNHumanBodyPoseObservationJointNameNose: @"nose",
            VNHumanBodyPoseObservationJointNameLeftEye: @"left_eye",
            VNHumanBodyPoseObservationJointNameRightEye: @"right_eye",
            VNHumanBodyPoseObservationJointNameLeftEar: @"left_ear",
            VNHumanBodyPoseObservationJointNameRightEar: @"right_ear",
            VNHumanBodyPoseObservationJointNameLeftShoulder: @"left_shoulder",
            VNHumanBodyPoseObservationJointNameRightShoulder: @"right_shoulder",
            VNHumanBodyPoseObservationJointNameNeck: @"neck",
            VNHumanBodyPoseObservationJointNameLeftElbow: @"left_elbow",
            VNHumanBodyPoseObservationJointNameRightElbow: @"right_elbow",
            VNHumanBodyPoseObservationJointNameLeftWrist: @"left_wrist",
            VNHumanBodyPoseObservationJointNameRightWrist: @"right_wrist",
            VNHumanBodyPoseObservationJointNameLeftHip: @"left_hip",
            VNHumanBodyPoseObservationJointNameRightHip: @"right_hip",
            VNHumanBodyPoseObservationJointNameRoot: @"root",
            VNHumanBodyPoseObservationJointNameLeftKnee: @"left_knee",
            VNHumanBodyPoseObservationJointNameRightKnee: @"right_knee",
            VNHumanBodyPoseObservationJointNameLeftAnkle: @"left_ankle",
            VNHumanBodyPoseObservationJointNameRightAnkle: @"right_ankle",
        };
    });
    return names[name] ?: name;
}

static CGImageRef _Nullable LoadImage(NSString *path) {
    NSURL *url = [NSURL fileURLWithPath:path];
    CGImageSourceRef source = CGImageSourceCreateWithURL(
        (__bridge CFURLRef)url, NULL
    );
    if (source == NULL) {
        return NULL;
    }
    CGImageRef image = CGImageSourceCreateImageAtIndex(source, 0, NULL);
    CFRelease(source);
    return image;
}

static NSDictionary *InspectFrame(NSString *path) {
    CGImageRef image = LoadImage(path);
    if (image == NULL) {
        return @{
            @"source": path,
            @"width": @0,
            @"height": @0,
            @"persons": @[],
            @"volleyballs": @[],
            @"poses": @[],
            @"errors": @[[NSString stringWithFormat:@"cannot decode image: %@", path]],
        };
    }

    VNDetectHumanRectanglesRequest *peopleRequest =
        [[VNDetectHumanRectanglesRequest alloc] init];
    peopleRequest.upperBodyOnly = NO;
    VNDetectHumanBodyPoseRequest *poseRequest =
        [[VNDetectHumanBodyPoseRequest alloc] init];
    VNImageRequestHandler *peopleHandler = [[VNImageRequestHandler alloc]
        initWithCGImage:image
        orientation:kCGImagePropertyOrientationUp
        options:@{}
    ];
    VNImageRequestHandler *poseHandler = [[VNImageRequestHandler alloc]
        initWithCGImage:image
        orientation:kCGImagePropertyOrientationUp
        options:@{}
    ];
    NSError *peopleError = nil;
    NSError *poseError = nil;
    BOOL peopleOK = [peopleHandler performRequests:@[peopleRequest]
                                             error:&peopleError];
    BOOL poseOK = [poseHandler performRequests:@[poseRequest]
                                         error:&poseError];

    NSMutableArray *persons = [NSMutableArray array];
    if (peopleOK) {
        for (VNHumanObservation *observation in peopleRequest.results ?: @[]) {
            [persons addObject:TopLeftBox(
                observation.boundingBox, observation.confidence
            )];
        }
    }

    NSMutableArray *poses = [NSMutableArray array];
    for (VNHumanBodyPoseObservation *observation
         in poseOK ? poseRequest.results ?: @[] : @[]) {
        NSError *pointsError = nil;
        NSDictionary<VNHumanBodyPoseObservationJointName, VNRecognizedPoint *> *
            points = [observation
                recognizedPointsForJointsGroupName:
                    VNHumanBodyPoseObservationJointsGroupNameAll
                error:&pointsError];
        if (points == nil) {
            continue;
        }
        NSMutableDictionary *joints = [NSMutableDictionary dictionary];
        for (VNHumanBodyPoseObservationJointName name in points) {
            VNRecognizedPoint *point = points[name];
            if (point.confidence > 0) {
                joints[CanonicalJointName(name)] = TopLeftJoint(point);
            }
        }
        [poses addObject:@{
            @"confidence": @(observation.confidence),
            @"joints": joints,
        }];
    }

    NSMutableArray *errors = [NSMutableArray array];
    if (!peopleOK) {
        [errors addObject:peopleError.localizedDescription
            ?: @"Apple Vision person request failed"];
    }
    if (!poseOK) {
        [errors addObject:poseError.localizedDescription
            ?: @"Apple Vision pose request failed"];
    }
    NSDictionary *result = @{
        @"source": path,
        @"width": @(CGImageGetWidth(image)),
        @"height": @(CGImageGetHeight(image)),
        @"persons": persons,
        @"volleyballs": @[],
        @"poses": poses,
        @"errors": errors,
    };
    CGImageRelease(image);
    return result;
}

int main(int argc, const char *argv[]) {
    @autoreleasepool {
        if (argc < 2) {
            fprintf(
                stderr,
                "usage: film_room_vision <frame.jpg> [frame.jpg ...]\n"
            );
            return 2;
        }

        NSMutableArray *frames = [NSMutableArray array];
        for (int index = 1; index < argc; index++) {
            NSString *path = [NSString stringWithUTF8String:argv[index]];
            [frames addObject:InspectFrame(path)];
        }
        NSDictionary *document = @{
            @"schema_version": @1,
            @"engine": @{
                @"id": @"film-room-vision",
                @"version": @"apple-vision-shadow-1",
                @"platform": @"macos",
                @"person_provider": @"VNDetectHumanRectanglesRequest",
                @"pose_provider": @"VNDetectHumanBodyPoseRequest",
                @"volleyball_provider": @"unimplemented",
            },
            @"frames": frames,
        };
        NSError *jsonError = nil;
        NSData *json = [NSJSONSerialization
            dataWithJSONObject:document
            options:NSJSONWritingPrettyPrinted | NSJSONWritingSortedKeys
            error:&jsonError];
        if (json == nil) {
            fprintf(stderr, "JSON encoding failed: %s\n",
                    jsonError.localizedDescription.UTF8String);
            return 2;
        }
        fwrite(json.bytes, 1, json.length, stdout);
        fputc('\n', stdout);
    }
    return 0;
}
