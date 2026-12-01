TARGET := iphone:clang:latest:12.0
ARCHS = arm64

# 直接产出 IPA（TrollStore 用），而不是 .deb
PACKAGE_FORMAT = ipa

include $(THEOS)/makefiles/common.mk

APPLICATION_NAME = OTAAgent

OTAAgent_FILES = $(wildcard Sources/*.m)
OTAAgent_FRAMEWORKS = UIKit Foundation
OTAAgent_ARC = yes
# ldid 伪签并附带 entitlements（TrollStore 安装时保留这些权限）
OTAAgent_CODESIGN_FLAGS = -Sentitlements.plist

include $(THEOS_MAKE_PATH)/application.mk
