Feature: Seller Management Flow
  This feature covers seller dashboard access, product management, stock handling, and order viewing

  # =====================================================
  # SELLER ACCESS
  # =====================================================

  Scenario: Access seller dashboard
    Given I am a logged in seller
    When I open the seller dashboard
    Then I should see my seller profile

  Scenario: Buyer cannot access seller dashboard
    Given I am a logged in buyer
    When I try to access the seller dashboard
    Then I should not be allowed

  # =====================================================
  # PRODUCT MANAGEMENT
  # =====================================================

  Scenario: Add product
    Given I am a seller
    When I create a new product
    Then the product should be saved

  Scenario: Edit product
    Given I have an existing product
    When I update the product details
    Then the product should be updated

  Scenario: Delete product
    Given I have an existing product
    When I delete the product
    Then the product should be removed

  Scenario: Toggle product availability
    Given I have an existing product
    When I toggle product availability
    Then the product status should change

  # =====================================================
  # STOCK MANAGEMENT
  # =====================================================

  Scenario: Increase stock
    Given I have an existing product
    When I increase stock by 5
    Then stock should increase

  Scenario: Decrease stock
    Given I have an existing product
    When I decrease stock by 3
    Then stock should decrease

  # =====================================================
  # ORDER MANAGEMENT
  # =====================================================

  Scenario: View seller orders
    Given I am a seller with orders
    When I view seller orders
    Then I should see my orders