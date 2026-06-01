USE cap2pj;
GO
--
-- 1. TẠO BẢNG dim_Provider
CREATE TABLE dim_Provider (
    ProviderID NVARCHAR(50) NOT NULL PRIMARY KEY,
    provider NVARCHAR(255)
);

-- 2. CHÈN DỮ LIỆU vào dim_Provider
INSERT INTO dim_Provider (ProviderID, provider)
SELECT DISTINCT
    ProviderID,
    provider
FROM pricing
WHERE ProviderID IS NOT NULL;
GO

-- 1. TẠO BẢNG dim_Region
CREATE TABLE dim_Region (
    RegionID NVARCHAR(50) NOT NULL PRIMARY KEY,
    area NVARCHAR(255),
    region NVARCHAR(255)
);

-- 2. CHÈN DỮ LIỆU vào dim_Region
INSERT INTO dim_Region (RegionID, region, area)
SELECT DISTINCT
    RegionID,
    region,
    area
FROM pricing
WHERE RegionID IS NOT NULL;
GO

-- 1. TẠO BẢNG dim_Product
CREATE TABLE dim_Product (
    ProductID NVARCHAR(50) NOT NULL PRIMARY KEY,
    product_name NVARCHAR(255) NULL, 
	service_name nvarchar(255) NULL,
    instance_type NVARCHAR(255) NULL,
    product_description NVARCHAR(255) NULL,
    storage_type NVARCHAR(255) NULL,
    network_performance NVARCHAR(255) NULL,
    tenancy NVARCHAR(255) NULL,
    capacity_status NVARCHAR(255) NULL,
    product_category NVARCHAR(255) NULL,
    service_id NVARCHAR(255) NULL
);

-- 2. CHÈN DỮ LIỆU vào dim_Product
INSERT INTO dim_Product (ProductID, product_name, service_name, instance_type, product_description, storage_type, network_performance, tenancy, capacity_status, product_category, service_id)
SELECT DISTINCT
    ProductID,
    product_name,
    service_name,
    instance_type,
    product_description,
    storage_type,
    network_performance,
    tenancy,
    capacity_status,
    product_category,
    service_id
FROM pricing
WHERE ProductID IS NOT NULL;
GO

-- 1. TẠO BẢNG dim_Pricing
CREATE TABLE dim_Pricing (
    PricingID NVARCHAR(50) NOT NULL PRIMARY KEY,
    unit NVARCHAR(255) NULL,
    currency NVARCHAR(255) NULL,
    price_type NVARCHAR(255) NULL
);

-- 2. CHÈN DỮ LIỆU vào dim_Pricing
INSERT INTO dim_Pricing (PricingID, unit, currency, price_type)
SELECT DISTINCT
    PricingID,
    unit,
    currency,
    price_type
FROM pricing
WHERE PricingID IS NOT NULL;
GO

-- 1. TẠO BẢNG dim_VM
CREATE TABLE dim_VM (
    vmID NVARCHAR(50) NOT NULL PRIMARY KEY,
    vmSizeNum NVARCHAR(255) NULL,
    vmSeries NVARCHAR(255) NULL,
    GPU_Type NVARCHAR(255) NULL,
    os_license NVARCHAR(255) NULL
);

-- 2. CHÈN DỮ LIỆU vào dim_VM
INSERT INTO dim_VM (vmID, vmSizeNum, vmSeries, GPU_Type, os_license)
SELECT DISTINCT
    vmID,
    vmSizeNum,
    vmSeries,
    GPU_Type,
    os_license
FROM pricing
WHERE vmID IS NOT NULL;
GO