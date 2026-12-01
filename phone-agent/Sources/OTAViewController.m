#import "OTAViewController.h"
#import "OTAHTTPServer.h"
#import "OTARootHelper.h"
#import <QuartzCore/QuartzCore.h>

@interface OTAViewController ()
@property (nonatomic, strong) OTAHTTPServer *server;
@property (nonatomic, strong) UILabel *addrLabel;
@property (nonatomic, strong) UILabel *statusLabel;
@property (nonatomic, strong) UITextView *logView;
@end

@implementation OTAViewController

- (void)viewDidLoad {
    [super viewDidLoad];
    self.title = @"OTAAgent";
    self.view.backgroundColor = [UIColor whiteColor];

    UILabel *title = [[UILabel alloc] initWithFrame:CGRectMake(20, 100, self.view.bounds.size.width - 40, 30)];
    title.text = @"延迟 OTA 文件接收器";
    title.font = [UIFont systemFontOfSize:20];
    title.textAlignment = NSTextAlignmentCenter;
    [self.view addSubview:title];

    self.addrLabel = [[UILabel alloc] initWithFrame:CGRectMake(20, 145, self.view.bounds.size.width - 40, 60)];
    self.addrLabel.numberOfLines = 0;
    self.addrLabel.font = [UIFont systemFontOfSize:13];
    self.addrLabel.textAlignment = NSTextAlignmentCenter;
    [self.view addSubview:self.addrLabel];

    self.statusLabel = [[UILabel alloc] initWithFrame:CGRectMake(20, 215, self.view.bounds.size.width - 40, 50)];
    self.statusLabel.numberOfLines = 0;
    self.statusLabel.font = [UIFont systemFontOfSize:13];
    self.statusLabel.textAlignment = NSTextAlignmentCenter;
    [self.view addSubview:self.statusLabel];

    UIButton *checkBtn = [UIButton buttonWithType:UIButtonTypeSystem];
    checkBtn.frame = CGRectMake(40, 280, (self.view.bounds.size.width - 120) / 2, 44);
    [checkBtn setTitle:@"刷新状态" forState:UIControlStateNormal];
    [checkBtn addTarget:self action:@selector(refreshStatus) forControlEvents:UIControlEventTouchUpInside];
    [self.view addSubview:checkBtn];

    UIButton *removeBtn = [UIButton buttonWithType:UIButtonTypeSystem];
    removeBtn.frame = CGRectMake(self.view.bounds.size.width / 2 + 20, 280, (self.view.bounds.size.width - 120) / 2, 44);
    [removeBtn setTitle:@"删除 plist（复原）" forState:UIControlStateNormal];
    [removeBtn addTarget:self action:@selector(removePlist) forControlEvents:UIControlEventTouchUpInside];
    [self.view addSubview:removeBtn];

    self.logView = [[UITextView alloc] initWithFrame:CGRectMake(20, 345, self.view.bounds.size.width - 40, 260)];
    self.logView.editable = NO;
    self.logView.font = [UIFont systemFontOfSize:12];
    self.logView.backgroundColor = [UIColor colorWithWhite:0.94 alpha:1];
    self.logView.layer.cornerRadius = 8;
    [self.view addSubview:self.logView];

    self.server = [[OTAHTTPServer alloc] init];
    __unsafe_unretained typeof(self) wf = self;
    self.server.onLog = ^(NSString *line) {
        dispatch_async(dispatch_get_main_queue(), ^{
            [wf appendLog:line];
        });
    };
    NSError *err = nil;
    BOOL ok = [self.server startOnPort:9488 error:&err];
    if (ok) {
        self.addrLabel.text = [NSString stringWithFormat:@"服务已启动\nhttp://%@:%d\n请保持此 App 在前台",
                               [self.server localIP], [self.server boundPort]];
        [self appendLog:[NSString stringWithFormat:@"监听 %@:%d", [self.server localIP], [self.server boundPort]]];
    } else {
        self.addrLabel.text = [NSString stringWithFormat:@"服务启动失败：%@", err.localizedDescription];
    }
    [self refreshStatus];
}

- (void)appendLog:(NSString *)line {
    NSDateFormatter *fmt = [[NSDateFormatter alloc] init];
    fmt.dateFormat = @"HH:mm:ss";
    NSString *ts = [fmt stringFromDate:[NSDate date]];
    self.logView.text = [NSString stringWithFormat:@"[%@] %@\n%@", ts, line, self.logView.text];
}

- (void)refreshStatus {
    self.statusLabel.text = [OTARootHelper statusText];
}

- (void)removePlist {
    BOOL ok = NO;
    NSString *out = [OTARootHelper removeManagedPlistResult:&ok];
    [self appendLog:[NSString stringWithFormat:@"删除：%@", ok ? @"成功" : @"失败"]];
    [self appendLog:out];
    [self refreshStatus];
}

@end
