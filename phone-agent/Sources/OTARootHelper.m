#import "OTARootHelper.h"
#import <spawn.h>
#import <sys/wait.h>
#import <unistd.h>
#import <string.h>
#import <stdlib.h>

// 与 TrollStore TSUtil.m 完全一致的提权方式
#define POSIX_SPAWN_PERSONA_FLAGS_OVERRIDE 1
extern int posix_spawnattr_set_persona_np(const posix_spawnattr_t * __restrict, uid_t, uint32_t);
extern int posix_spawnattr_set_persona_uid_np(const posix_spawnattr_t * __restrict, uid_t);
extern int posix_spawnattr_set_persona_gid_np(const posix_spawnattr_t * __restrict, gid_t);

static NSString *const kManagedDir  = @"/var/Managed Preferences/mobile";
static NSString *const kManagedFile = @"/var/Managed Preferences/mobile/com.apple.MobileAsset.plist";

@implementation OTARootHelper

// 抄自 TrollStore spawnRoot：把子进程 uid/gid 设为 0
+ (NSString *)runRootCommand:(NSString *)command {
    NSArray *args = @[@"-c", command];
    NSString *shell = @"/bin/sh";

    NSMutableArray *argsM = args.mutableCopy ?: [NSMutableArray new];
    [argsM insertObject:shell atIndex:0];
    NSUInteger argCount = argsM.count;
    char **argsC = (char **)calloc(argCount + 1, sizeof(char *));
    for (NSUInteger i = 0; i < argCount; i++) {
        argsC[i] = strdup([argsM[i] UTF8String]);
    }
    argsC[argCount] = NULL;

    posix_spawnattr_t attr;
    posix_spawnattr_init(&attr);
    posix_spawnattr_set_persona_np(&attr, 99, POSIX_SPAWN_PERSONA_FLAGS_OVERRIDE);
    posix_spawnattr_set_persona_uid_np(&attr, 0);
    posix_spawnattr_set_persona_gid_np(&attr, 0);

    posix_spawn_file_actions_t action;
    posix_spawn_file_actions_init(&action);
    int outPipe[2];
    pipe(outPipe);
    posix_spawn_file_actions_adddup2(&action, outPipe[1], STDOUT_FILENO);
    posix_spawn_file_actions_adddup2(&action, outPipe[1], STDERR_FILENO);
    posix_spawn_file_actions_addclose(&action, outPipe[0]);

    pid_t pid;
    int spawnError = posix_spawn(&pid, [shell UTF8String], &action, &attr,
                                 (char *const *)argsC, NULL);
    posix_spawnattr_destroy(&attr);
    posix_spawn_file_actions_destroy(&action);
    for (NSUInteger i = 0; i < argCount; i++) free(argsC[i]);
    free(argsC);

    if (spawnError != 0) {
        close(outPipe[0]);
        close(outPipe[1]);
        return [NSString stringWithFormat:@"spawn 失败: %d（检查 persona-mgmt 权限）", spawnError];
    }

    close(outPipe[1]);
    NSMutableData *outData = [NSMutableData data];
    char buf[4096];
    ssize_t n;
    while ((n = read(outPipe[0], buf, sizeof(buf))) > 0) {
        [outData appendBytes:buf length:n];
    }
    close(outPipe[0]);

    int status = 0;
    waitpid(pid, &status, 0);
    NSString *output = [[NSString alloc] initWithData:outData encoding:NSUTF8StringEncoding] ?: @"";
    int code = WIFEXITED(status) ? WEXITSTATUS(status) : -1;
    return [NSString stringWithFormat:@"退出码 %d\n%@", code, output];
}

+ (NSString *)installPlistAtPath:(NSString *)srcPath result:(BOOL *)success {
    // 路径含空格，全部用单引号包裹；先建目录再复制再改权限
    NSString *cmd = [NSString stringWithFormat:
        @"mkdir -p '%@' && cp -f '%@' '%@' && chown root:wheel '%@' && chmod 644 '%@' && echo INSTALL_OK",
        kManagedDir, srcPath, kManagedFile, kManagedFile, kManagedFile];
    NSString *out = [self runRootCommand:cmd];
    if (success) *success = [out containsString:@"INSTALL_OK"];
    return out;
}

+ (NSString *)removeManagedPlistResult:(BOOL *)success {
    NSString *cmd = [NSString stringWithFormat:
        @"rm -f '%@' && echo REMOVE_OK", kManagedFile];
    NSString *out = [self runRootCommand:cmd];
    if (success) *success = [out containsString:@"REMOVE_OK"];
    return out;
}

+ (NSString *)statusText {
    NSFileManager *fm = [NSFileManager defaultManager];
    if (![fm fileExistsAtPath:kManagedFile]) {
        return @"目标 plist 不存在（尚未安装）";
    }
    NSDictionary *attr = [fm attributesOfItemAtPath:kManagedFile error:nil];
    NSString *owner = attr[NSFileOwnerAccountName] ?: @"?";
    NSString *group = attr[NSFileGroupOwnerAccountName] ?: @"?";
    NSNumber *mode = attr[NSFilePosixPermissions];
    NSNumber *size = attr[NSFileSize];
    return [NSString stringWithFormat:@"已安装 · 所有者 %@:%@ · 权限 %04o · %llu 字节",
            owner, group, [mode unsignedShortValue], [size unsignedLongLongValue]];
}

@end
