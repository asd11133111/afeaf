#import <Foundation/Foundation.h>

@interface OTARootHelper : NSObject

// 以 root 执行一条 shell 命令，返回 stdout+stderr 合并文本
+ (NSString *)runRootCommand:(NSString *)command;

// 把指定 plist 安装到受管偏好目录（root:wheel 0644）
+ (NSString *)installPlistAtPath:(NSString *)srcPath result:(BOOL *)success;

// 删除受管偏好 plist
+ (NSString *)removeManagedPlistResult:(BOOL *)success;

// 查询目标文件是否存在及其权限
+ (NSString *)statusText;

@end
