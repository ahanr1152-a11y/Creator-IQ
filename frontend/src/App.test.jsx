import {describe,it,expect} from 'vitest';
import {render,screen} from '@testing-library/react';
import {MemoryRouter} from 'react-router-dom';
import App from './App';

describe('landing page',()=>{it('shows product promise and planner call to action',()=>{render(<MemoryRouter><App/></MemoryRouter>);expect(screen.getByText(/Stop guessing/i)).toBeInTheDocument();expect(screen.getByRole('button',{name:/Launch AI planner/i})).toBeInTheDocument()})});
