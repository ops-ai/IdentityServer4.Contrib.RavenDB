using IdentityServer4.Stores.Serialization;
using Newtonsoft.Json;
using Raven.Client.Documents;
using Raven.Client.Json.Serialization.NewtonsoftJson;
using Raven.TestDriver;
using System;

namespace IdentityServer4.Contrib.RavenDB.Tests.Common
{
    public class RavenIdentityServerTestBase : RavenTestDriver
    {
        static RavenIdentityServerTestBase()
        {
            // Match the test runtime and let the embedded server resolve its ASP.NET Core runtime on it.
            Environment.SetEnvironmentVariable("DOTNET_ROLL_FORWARD", "Major");
            ConfigureServer(new TestServerOptions { FrameworkVersion = Environment.Version.ToString() });
        }

        protected override void PreInitialize(IDocumentStore documentStore)
        {
            var serializerConventions = new NewtonsoftJsonSerializationConventions();
            serializerConventions.CustomizeJsonSerializer += (JsonSerializer serializer) =>
            {
                serializer.Converters.Add(new ClaimConverter());
                serializer.Converters.Add(new ClaimsPrincipalConverter());
            };

            documentStore.Conventions.Serialization = serializerConventions;
        }
    }
}
