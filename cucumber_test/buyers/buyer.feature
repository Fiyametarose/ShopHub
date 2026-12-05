Feature: Buyer E-commerce Flow
  This feature covers all buyer actions including cart, checkout, payment, coupon, and refund

  # =====================================================
  # CART MANAGEMENT
  # =====================================================

  Scenario: Add item to cart
    Given I am a logged in buyer
    And a product exists
    When I add the product to cart
    Then my cart should contain 1 item

  Scenario: Add same item twice
    Given I have a product in cart
    When I add the same product again
    Then the quantity should be 2

  Scenario: Remove item from cart
    Given I have a product in cart
    When I remove the product from cart
    Then my cart should be empty

  Scenario: Reduce quantity of item
    Given I have a product with quantity 2 in cart
    When I remove one quantity of the product
    Then the quantity should be 1

  # =====================================================
  # CHECKOUT PROCESS
  # =====================================================

  Scenario: Checkout with new addresses
    Given I have items in cart
    When I enter shipping and billing details
    Then the order should have shipping and billing addresses

  Scenario: Checkout with same billing address
    Given I have items in cart
    When I select same billing address
    Then billing address should equal shipping address

  Scenario: Checkout using default addresses
    Given I have default shipping and billing addresses
    When I choose to use default addresses
    Then the order should use default addresses

  # =====================================================
  # PAYMENT PROCESS
  # =====================================================

  Scenario: Successful payment with Stripe
    Given I have a checkout order
    When I pay using Stripe
    Then the order should be marked as completed

  Scenario: Payment fails due to invalid token
    Given I have a checkout order
    When I pay with invalid payment details
    Then the payment should fail

  # =====================================================
  # COUPON APPLICATION
  # =====================================================

  Scenario: Apply valid coupon
    Given I have a checkout order
    And a valid coupon exists
    When I apply the coupon
    Then the order total should be reduced

  Scenario: Apply invalid coupon
    Given I have a checkout order
    When I apply an invalid coupon
    Then the coupon should not be applied

  # =====================================================
  # REFUND PROCESS
  # =====================================================

  Scenario: Request refund successfully
    Given I have a completed order
    When I request a refund using reference code
    Then a refund record should be created

  Scenario: Request refund with invalid reference
    Given I have no matching order
    When I request a refund using invalid reference code
    Then the refund request should fail