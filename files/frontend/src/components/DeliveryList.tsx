import React from 'react';
import '../styles/DeliveryList.css';

interface Delivery {
  id: string;
  name: string;
}

interface Props {
  deliveries: Delivery[];
  onRemove: (id: string) => void;
}

export default function DeliveryList({ deliveries, onRemove }: Props) {
  return (
    <div className="delivery-list">
      {deliveries.map((delivery, index) => (
        <div key={delivery.id} className="delivery-item">
          <span className="number">{index + 1}</span>
          <span className="address">{delivery.name}</span>
          <button onClick={() => onRemove(delivery.id)} className="remove">✕</button>
        </div>
      ))}
      <p className="count">{deliveries.length} deliveries</p>
    </div>
  );
}