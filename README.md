# IdentityServer 4 RavenDB stores

[![RavenDB integration coverage workflow status](https://github.com/ops-ai/IdentityServer4.Contrib.RavenDB/actions/workflows/coverage.yml/badge.svg?branch=develop)](https://github.com/ops-ai/IdentityServer4.Contrib.RavenDB/actions/workflows/coverage.yml?query=branch%3Adevelop)
[![Build Status](https://opsai.visualstudio.com/BeyondAuth/_apis/build/status/ops-ai.IdentityServer4.Contrib.RavenDB?branchName=develop)](https://opsai.visualstudio.com/BeyondAuth/_build/latest?definitionId=4&branchName=develop)
![CodeQL](https://github.com/ops-ai/IdentityServer4.Contrib.RavenDB/workflows/CodeQL/badge.svg)

[![NuGet Status](https://img.shields.io/nuget/v/IdentityServer4.Contrib.RavenDB.svg?style=flat)](https://www.nuget.org/packages/IdentityServer4.Contrib.RavenDB/)
[![NuGet Count](https://img.shields.io/nuget/dt/IdentityServer4.Contrib.RavenDB.svg)](https://www.nuget.org/packages/IdentityServer4.Contrib.RavenDB/)

### Enable Document Expiration
```
await store.Maintenance.SendAsync(new ConfigureExpirationOperation(new ExpirationConfiguration
{
    Disabled = false,
    DeleteFrequencyInSec = 60
}));
```


### Register Claims and Principals custom IdentityServer serializers
```
documentStore.Conventions.CustomizeJsonSerializer += (JsonSerializer serializer) =>
{
    serializer.Converters.Add(new ClaimConverter());
    serializer.Converters.Add(new ClaimsPrincipalConverter());
};
```
