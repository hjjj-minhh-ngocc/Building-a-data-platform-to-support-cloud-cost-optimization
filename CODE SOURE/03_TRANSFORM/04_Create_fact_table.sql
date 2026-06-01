USE cap2pj;
GO

-- Tạo bảng FACT
CREATE TABLE fact_Pricing (
    -- Khóa chính của bảng FACT (tùy chọn, có thể dùng surrogate key)
    FactID INT IDENTITY(1,1) PRIMARY KEY,
    
    -- Khóa ngoại đến các bảng DIM
    ProviderID NVARCHAR(50) NOT NULL,
    RegionID NVARCHAR(50) NOT NULL,
    ProductID NVARCHAR(50) NOT NULL,
    PricingID NVARCHAR(50) NOT NULL,
    vmID NVARCHAR(50) NOT NULL,
    
    -- Các cột số liệu (measures/facts)
    vcpu DECIMAL(18,4) NULL,
    memory DECIMAL(18,4) NULL,
    price_per_unit DECIMAL(18,6) NULL,
    cost_per_vcpu DECIMAL(18,6) NULL,
    cost_per_ram DECIMAL(18,6) NULL,
    
    -- Các ràng buộc khóa ngoại
    CONSTRAINT FK_fact_Pricing_Provider FOREIGN KEY (ProviderID) 
        REFERENCES dim_Provider(ProviderID),
    CONSTRAINT FK_fact_Pricing_Region FOREIGN KEY (RegionID) 
        REFERENCES dim_Region(RegionID),
    CONSTRAINT FK_fact_Pricing_Product FOREIGN KEY (ProductID) 
        REFERENCES dim_Product(ProductID),
    CONSTRAINT FK_fact_Pricing_Pricing FOREIGN KEY (PricingID) 
        REFERENCES dim_Pricing(PricingID),
    CONSTRAINT FK_fact_Pricing_VM FOREIGN KEY (vmID) 
        REFERENCES dim_VM(vmID),
    
    -- Có thể thêm chỉ mục cho hiệu suất truy vấn
    CONSTRAINT IX_fact_Pricing_DimKeys UNIQUE (ProviderID, RegionID, ProductID, PricingID, vmID)
);
GO

-- Chèn dữ liệu từ bảng pricing vào bảng FACT
INSERT INTO fact_Pricing (
    ProviderID,
    RegionID,
    ProductID,
    PricingID,
    vmID,
    vcpu,
    memory,
    price_per_unit,
    cost_per_vcpu,
    cost_per_ram
)
SELECT 
    p.ProviderID,
    p.RegionID,
    p.ProductID,
    p.PricingID,
    p.vmID,
    p.vcpu,
    p.memory,
    p.price_per_unit,
    p.cost_per_vcpu,
    p.cost_per_ram
FROM pricing p
WHERE 
    p.ProviderID IS NOT NULL
    AND p.RegionID IS NOT NULL
    AND p.ProductID IS NOT NULL
    AND p.PricingID IS NOT NULL
    AND p.vmID IS NOT NULL
    -- Đảm bảo các khóa tồn tại trong bảng DIM (tùy chọn nhưng tốt cho tính toàn vẹn)
    AND EXISTS (SELECT 1 FROM dim_Provider dp WHERE dp.ProviderID = p.ProviderID)
    AND EXISTS (SELECT 1 FROM dim_Region dr WHERE dr.RegionID = p.RegionID)
    AND EXISTS (SELECT 1 FROM dim_Product dpr WHERE dpr.ProductID = p.ProductID)
    AND EXISTS (SELECT 1 FROM dim_Pricing dpri WHERE dpri.PricingID = p.PricingID)
    AND EXISTS (SELECT 1 FROM dim_VM dv WHERE dv.vmID = p.vmID);
GO

-- Tạo chỉ mục để tối ưu truy vấn JOIN với các bảng DIM
CREATE INDEX IX_fact_Pricing_ProviderID ON fact_Pricing(ProviderID);
CREATE INDEX IX_fact_Pricing_RegionID ON fact_Pricing(RegionID);
CREATE INDEX IX_fact_Pricing_ProductID ON fact_Pricing(ProductID);
CREATE INDEX IX_fact_Pricing_PricingID ON fact_Pricing(PricingID);
CREATE INDEX IX_fact_Pricing_vmID ON fact_Pricing(vmID);
GO