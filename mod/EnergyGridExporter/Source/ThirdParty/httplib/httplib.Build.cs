using System.IO;
using UnrealBuildTool;

using System.IO;
using UnrealBuildTool;

public class httplib : ModuleRules
{
    public httplib(ReadOnlyTargetRules Target) : base(Target)
    {
        Type = ModuleType.External;

        PublicIncludePaths.Add(Path.Combine(ModuleDirectory, "include"));
        PublicIncludePaths.Add(Path.Combine(ModuleDirectory, "include/openssl"));

        // Disable ALL optional features
        // PublicDefinitions.Remove("CPPHTTPLIB_OPENSSL_SUPPORT");
        // PublicDefinitions.Remove("CPPHTTPLIB_ZLIB_SUPPORT");
        // PublicDefinitions.Remove("CPPHTTPLIB_BROTLI_SUPPORT");

        if (Target.Platform == UnrealTargetPlatform.Linux)
        {
            PublicDefinitions.Add("CPPHTTPLIB_NO_FILE_SYSTEM=1");
        }

        if (Target.Platform == UnrealTargetPlatform.Win64)
        {
            PublicDefinitions.Add("_WIN32_WINNT=0x0A00");
            PublicDefinitions.Add("WINVER=0x0A00");
            PublicDefinitions.Add("NTDDI_VERSION=0x0A000000");

            PublicSystemLibraries.Add("ws2_32.lib");
            PublicSystemLibraries.Add("crypt32.lib");
        }
    }
}